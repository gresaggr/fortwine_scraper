# -*- coding: utf-8 -*-
import re

import scrapy

from fortwine_scraper.items import WineItem


IN_STOCK = "в наличии"
OUT_OF_STOCK = "нет в наличии"
VOLUME_LABEL_1 = "объем"
VOLUME_LABEL_2 = "объём"
ML_UNIT = "мл"
L_UNIT = "л"


class WineSpider(scrapy.Spider):
    name = "fortwine"
    allowed_domains = ["fortwine.ru"]

    start_urls = [
        "https://fortwine.ru/vino/",
        "https://fortwine.ru/igristye_vina/",
    ]

    def parse(self, response):
        """Парсит страницу-листинг: собирает ссылки на товары и следует пагинации."""
        product_links = response.css("div.product_card a.product_image::attr(href)").getall()
        for link in product_links:
            yield response.follow(link, callback=self.parse_product)

        next_href = response.css("a.next::attr(href), li.next a::attr(href)").get()
        if next_href:
            yield response.follow(next_href, callback=self.parse)
        elif product_links:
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

        item["name"] = (
            detail.css("div.item.name::text").get("").strip()
            or detail.css("meta[itemprop='name']::attr(content)").get("").strip()
            or None
        )

        item["vintage"] = self._extract_vintage(
            detail.css("a.item.active::text").get(""),
            response.url,
        )

        item["availability"] = self._extract_availability(detail)

        img_src = detail.css("img.product_img::attr(src)").get()
        item["image_url"] = response.urljoin(img_src) if img_src else None

        item["price"] = self._extract_price(detail)
        item["currency"] = detail.css("meta[itemprop='priceCurrency']::attr(content)").get("RUB").strip() or "RUB"

        item["volume"] = self._extract_volume(detail)

        item_id = self._item_id(response)
        min_qty_attr = detail.css(f"input#quantity_{item_id}").attrib.get("min") if item_id else None
        item["min_order_qty"] = self._safe_int(min_qty_attr, default=1, min_value=1)

        yield item

    @staticmethod
    def _extract_vintage(sku_text: str, url: str) -> str | None:
        for source in (sku_text, url):
            match = re.search(r"\b(19|20)\d{2}\b", source)
            if match:
                return match.group()
        return None

    @staticmethod
    def _extract_availability(detail) -> str:
        qty_text = detail.css("div.quantity_text::text").get("").strip().lower()
        css_class = detail.css("div.quantity_text::attr(class)").get("").lower()

        if IN_STOCK in qty_text or "many" in css_class:
            return IN_STOCK
        if qty_text:
            return qty_text
        return OUT_OF_STOCK

    @staticmethod
    def _extract_price(detail) -> float | None:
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
        for row in detail.css("div.item.row"):
            label = row.css("div.name::text").get("").strip().lower()
            if VOLUME_LABEL_1 in label or VOLUME_LABEL_2 in label:
                raw = row.css("a.val::text").get("").strip()
                if raw:
                    return WineSpider._normalise_volume(raw)

        raw = detail.css("div.sku_list div.name::text").get("").strip().rstrip(":")
        return WineSpider._normalise_volume(raw) if raw else None

    @staticmethod
    def _normalise_volume(raw: str) -> str | None:
        raw = raw.strip().lower().replace(",", ".")

        ml_match = re.search(rf"([\d.]+)\s*{ML_UNIT}", raw)
        if ml_match:
            return f"{int(float(ml_match.group(1)))}ml"

        l_match = re.search(rf"([\d.]+)\s*{L_UNIT}", raw)
        if l_match:
            return f"{int(float(l_match.group(1)) * 1000)}ml"

        num_match = re.search(r"[\d.]+", raw)
        if num_match:
            value = float(num_match.group())
            ml = value * 1000 if value < 10 else value
            return f"{int(ml)}ml"

        return None

    @staticmethod
    def _item_id(response) -> str:
        div_id = response.css("div[id^='bx_']::attr(id)").get("")
        for part in reversed(div_id.split("_")):
            if part.isdigit():
                return part
        return ""

    @staticmethod
    def _current_page(url: str) -> int:
        match = re.search(r"PAGEN_1=(\d+)", url)
        return int(match.group(1)) if match else 1

    @staticmethod
    def _next_page_url(url: str, page: int) -> str:
        base = url.split("?")[0].rstrip("/") + "/"
        return f"{base}?PAGEN_1={page}"

    @staticmethod
    def _safe_int(value, default: int = 1, min_value: int | None = None) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            parsed = default
        if min_value is not None:
            parsed = max(min_value, parsed)
        return parsed
