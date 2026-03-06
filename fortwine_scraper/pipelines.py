import re
import logging
from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


logger = logging.getLogger(__name__)


class DeduplicatePipeline:
    """Отбрасывает товары с уже встреченным URL."""

    def __init__(self):
        # Множество URL, которые уже были обработаны
        self.seen_urls: set[str] = set()

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        url = adapter.get("url")

        if not url:
            raise DropItem("Товар без URL — пропускаем")

        if url in self.seen_urls:
            raise DropItem(f"Дубликат: {url}")

        self.seen_urls.add(url)
        return item


class CleaningPipeline:
    """Очищает и нормализует все текстовые поля."""

    # Допустимые коды валют
    VALID_CURRENCIES = {"RUB", "USD", "EUR"}

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        # Очищаем строковые поля от лишних пробелов и непечатаемых символов
        for field in ("name", "availability", "volume", "currency"):
            value = adapter.get(field)
            if isinstance(value, str):
                adapter[field] = self._clean_str(value)

        # Нормализуем валюту: приводим к верхнему регистру, фолбэк — RUB
        currency = adapter.get("currency") or "RUB"
        adapter["currency"] = currency.upper() if currency.upper() in self.VALID_CURRENCIES else "RUB"

        # Убеждаемся, что min_order_qty — положительное целое
        min_qty = adapter.get("min_order_qty")
        try:
            adapter["min_order_qty"] = max(1, int(min_qty)) if min_qty is not None else 1
        except (ValueError, TypeError):
            adapter["min_order_qty"] = 1

        # Убеждаемся, что price — float или None
        price = adapter.get("price")
        if price is not None:
            try:
                adapter["price"] = round(float(price), 2)
            except (ValueError, TypeError):
                adapter["price"] = None

        return item

    @staticmethod
    def _clean_str(value: str) -> str:
        """Убираем лишние пробелы и управляющие символы."""
        value = re.sub(r"[\x00-\x1f\x7f]", "", value)  # управляющие символы
        return " ".join(value.split())                   # нормализуем пробелы


class ValidationPipeline:
    """Отбрасывает товары, не прошедшие минимальную валидацию."""

    # Поля, обязательные для наличия непустого значения
    REQUIRED_FIELDS = ("name", "url", "price")

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        for field in self.REQUIRED_FIELDS:
            value = adapter.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise DropItem(f"Отсутствует обязательное поле '{field}': {adapter.get('url')}")

        # Цена должна быть положительной
        price = adapter.get("price")
        if price is not None and price <= 0:
            raise DropItem(f"Некорректная цена ({price}): {adapter.get('url')}")

        return item