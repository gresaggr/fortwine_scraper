import scrapy


def serialize_price(value):
    """Округляем цену до 2 знаков после запятой."""
    if value is None:
        return None
    return round(float(value), 2)


class WineItem(scrapy.Item):
    # Название вина (транслитерированное)
    name = scrapy.Field()

    # Год урожая, строка вида "2022"
    vintage = scrapy.Field()

    # Статус наличия: "в наличии" / "нет в наличии" / иной текст
    availability = scrapy.Field()

    # Полный URL изображения
    image_url = scrapy.Field()

    # Цена (float, округлённая до 2 знаков)
    price = scrapy.Field(serializer=serialize_price)

    # Валюта, по умолчанию RUB
    currency = scrapy.Field()

    # Объём в нормализованном формате, например "750ml"
    volume = scrapy.Field()

    # Минимальное количество для заказа (int, по умолчанию 1)
    min_order_qty = scrapy.Field()

    # URL страницы товара
    url = scrapy.Field()