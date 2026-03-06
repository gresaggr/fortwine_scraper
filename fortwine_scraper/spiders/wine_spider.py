import re
import scrapy
from fortwine_scraper.items import WineItem


class WineSpider(scrapy.Spider):
    name = "fortwine"
    allowed_domains = ["fortwine.ru"]

    # Корневые страницы каталогов
    start_urls = [
        "https://fortwine.ru/vino/",
        "https://fortwine.ru/igristye_vina/",
    ]

    def parse(self, response):
        """Парсит страницу-листинг: отдаёт запросы на товары и следует пагинации."""

        # Карточки товаров на текущей странице
        product_links = response.css("div.product_card a.product_image::attr(href)").getall()
        for link in product_links:
            yield response.follow(link, callback=self.parse_product)

        # Пагинация: сначала ищем явную ссылку «следующая страница»
        next_href = response.css("a.next::attr(href), li.next a::attr(href)").get()
        if next_href:
            yield response.follow(next_href, callback=self.parse)
        elif product_links:
            # Фолбэк: инкрементируем PAGEN_1 пока страница возвращает товары
            current = self._current_page(response.url)
            next_url = self._next_page_url(response.url, current + 1)
            yield scrapy.Request(next_url, callback=self.parse)

    def parse_product(self, response):
        """Парсит страницу товара и возвращает заполненный WineItem."""

        detail = response.css("div.product_detail")
        if not detail:
            self.logger.warning("Блок product_detail не найден: %s", response.url)
            return

        item = WineItem()
        item["url"] = response.url

        # Название товара
        item["name"] = (
                detail.css("div.item.name::text").get("").strip()
                or detail.css("meta[itemprop='name']::attr(content)").get("").strip()
                or None
        )

        # Год урожая: ищем в активной SKU-ссылке, затем в URL
        item["vintage"] = self._extract_vintage(
            detail.css("a.item.active::text").get(""),
            response.url,
        )

        # Статус наличия товара
        item["availability"] = self._extract_availability(detail)

        # URL изображения товара
        img_src = detail.css("img.product_img::attr(src)").get()
        item["image_url"] = response.urljoin(img_src) if img_src else None

        # Цена и валюта
        item["price"] = self._extract_price(detail)
        item["currency"] = (
                detail.css("meta[itemprop='priceCurrency']::attr(content)").get("RUB").strip() or "RUB"
        )

        # Объём в нормализованном виде (например "750ml")
        item["volume"] = self._extract_volume(detail)

        # Минимальное количество для заказа
        item_id = self._item_id(response)
        min_qty_attr = detail.css(f"input#quantity_{item_id}").attrib.get("min") if item_id else None
        item["min_order_qty"] = int(min_qty_attr) if min_qty_attr else 1

        yield item

    # ── Вспомогательные методы извлечения ─────────────────────────────────────

    @staticmethod
    def _extract_vintage(sku_text: str, url: str) -> str | None:
        """Извлекает год урожая из текста SKU или URL страницы."""
        for source in (sku_text, url):
            m = re.search(r"\b(19|20)\d{2}\b", source)
            if m:
                return m.group()
        return None

    @staticmethod
    def _extract_availability(detail) -> str:
        """Определяет статус наличия товара по тексту и CSS-классам."""
        qty_text = detail.css("div.quantity_text::text").get("").strip().lower()
        css_class = detail.css("div.quantity_text::attr(class)").get("").lower()

        if "в наличии" in qty_text or "many" in css_class:
            return "в наличии"
        if qty_text:
            return qty_text
        return "нет в наличии"

    @staticmethod
    def _extract_price(detail) -> float | None:
        """Парсит цену из текстового узла или мета-тега itemprop."""
        price_raw = (
                detail.css("div.price::text").get("")
                or detail.css("meta[itemprop='price']::attr(content)").get("")
        ).strip()
        price_clean = re.sub(r"[^\d.,]", "", price_raw).replace(",", ".")
        try:
            return float(price_clean) if price_clean else None
        except ValueError:
            return None

    @staticmethod
    def _extract_volume(detail) -> str | None:
        """Извлекает объём из таблицы характеристик или списка SKU."""
        # Ищем строку «Объём» в таблице характеристик
        for row in detail.css("div.item.row"):
            label = row.css("div.name::text").get("").strip().lower()
            if "объем" in label or "объём" in label:
                raw = row.css("a.val::text").get("").strip()
                if raw:
                    return WineSpider._normalise_volume(raw)

        # Фолбэк: список SKU (например "0,75 Л:")
        raw = detail.css("div.sku_list div.name::text").get("").strip().rstrip(":")
        return WineSpider._normalise_volume(raw) if raw else None

    @staticmethod
    def _normalise_volume(raw: str) -> str | None:
        """Приводит объём к единому формату: '0,75 Л' / '750 мл' / '0.75' → '750ml'."""
        raw = raw.strip().lower().replace(",", ".")

        # Миллилитры: «750 мл»
        ml_match = re.search(r"([\d.]+)\s*мл", raw)
        if ml_match:
            return f"{int(float(ml_match.group(1)))}ml"

        # Литры: «0.75 л»
        l_match = re.search(r"([\d.]+)\s*л", raw)
        if l_match:
            return f"{int(float(l_match.group(1)) * 1000)}ml"

        # Просто число: считаем литрами если < 10, иначе мл
        num_match = re.search(r"[\d.]+", raw)
        if num_match:
            val = float(num_match.group())
            ml = val * 1000 if val < 10 else val
            return f"{int(ml)}ml"

        return None

    @staticmethod
    def _item_id(response) -> str:
        """Извлекает числовой ID товара из атрибута id обёртки bx_."""
        div_id = response.css("div[id^='bx_']::attr(id)").get("")
        # Формат: bx_<hash>_<product_id>
        for part in reversed(div_id.split("_")):
            if part.isdigit():
                return part
        return ""

    @staticmethod
    def _current_page(url: str) -> int:
        """Возвращает текущий номер страницы из параметра PAGEN_1 в URL."""
        m = re.search(r"PAGEN_1=(\d+)", url)
        return int(m.group(1)) if m else 1

    @staticmethod
    def _next_page_url(url: str, page: int) -> str:
        """Формирует URL следующей страницы с параметром PAGEN_1."""
        base = url.split("?")[0].rstrip("/") + "/"
        return f"{base}?PAGEN_1={page}"
