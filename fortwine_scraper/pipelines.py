import logging
import re
from urllib.parse import urlsplit, urlunsplit

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem


logger = logging.getLogger(__name__)


def _canonicalize_url(url: str) -> str:
    """Нормализует URL для стабильной дедупликации."""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


class DeduplicatePipeline:
    """Отбрасывает товары с уже встреченным URL."""

    def __init__(self):
        self.seen_urls: set[str] = set()

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        url = adapter.get("url")

        if not url:
            raise DropItem("Товар без URL — пропускаем")

        canonical_url = _canonicalize_url(url)
        adapter["url"] = canonical_url

        if canonical_url in self.seen_urls:
            raise DropItem(f"Дубликат: {canonical_url}")

        self.seen_urls.add(canonical_url)
        return item


class CleaningPipeline:
    """Очищает и нормализует текстовые и числовые поля."""

    VALID_CURRENCIES = {"RUB", "USD", "EUR"}

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        for field in ("name", "availability", "volume", "currency"):
            value = adapter.get(field)
            if isinstance(value, str):
                adapter[field] = self._clean_str(value)

        currency = adapter.get("currency") or "RUB"
        adapter["currency"] = currency.upper() if currency.upper() in self.VALID_CURRENCIES else "RUB"

        min_qty = adapter.get("min_order_qty")
        try:
            adapter["min_order_qty"] = max(1, int(min_qty)) if min_qty is not None else 1
        except (ValueError, TypeError):
            adapter["min_order_qty"] = 1

        price = adapter.get("price")
        if price is not None:
            try:
                adapter["price"] = round(float(price), 2)
            except (ValueError, TypeError):
                adapter["price"] = None

        return item

    @staticmethod
    def _clean_str(value: str) -> str:
        value = re.sub(r"[\x00-\x1f\x7f]", "", value)
        return " ".join(value.split())


class ValidationPipeline:
    """Отбрасывает товары, не прошедшие минимальную валидацию."""

    REQUIRED_FIELDS = ("name", "url", "price")

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        for field in self.REQUIRED_FIELDS:
            value = adapter.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise DropItem(f"Отсутствует обязательное поле '{field}': {adapter.get('url')}")

        price = adapter.get("price")
        if price is not None and price <= 0:
            raise DropItem(f"Некорректная цена ({price}): {adapter.get('url')}")

        return item

