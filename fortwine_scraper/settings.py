BOT_NAME = "fortwine_scraper"

SPIDER_MODULES = ["fortwine_scraper.spiders"]
NEWSPIDER_MODULE = "fortwine_scraper.spiders"

# Соблюдать ли директивы robots.txt (False — игнорировать)
ROBOTSTXT_OBEY = False

# Задержка между запросами к одному домену (в секундах)
DOWNLOAD_DELAY = 1.5

# Случайный разброс задержки: от 0.5×DOWNLOAD_DELAY до 1.5×DOWNLOAD_DELAY
RANDOMIZE_DOWNLOAD_DELAY = True

# Максимальное число одновременных запросов ко всем сайтам
CONCURRENT_REQUESTS = 8

# Максимальное число одновременных запросов к одному домену
CONCURRENT_REQUESTS_PER_DOMAIN = 8

# Число повторных попыток при ошибке
RETRY_TIMES = 3

# HTTP-коды, при которых запрос повторяется
RETRY_HTTP_CODES = [500, 502, 503, 504, 403, 408, 429]

# Список прокси для ротации (формат: user:pass@host:port или host:port)
# Используется вместе с scrapy-rotating-proxies; здесь — Tor-ротатор в Docker
ROTATING_PROXY_LIST = ["admin:admin@127.0.0.1:9000"]

# User-Agent, который паук отправляет в заголовках запросов
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Настройки экспорта результатов
FEEDS = {
    "wines.json": {
        "format": "json",
        "encoding": "utf8",
        "indent": 4,
        "overwrite": True,
    }
}

# Конвейеры обработки (число — приоритет выполнения; меньше = раньше)
ITEM_PIPELINES = {
    "fortwine_scraper.pipelines.DeduplicatePipeline": 100,  # сначала дедупликация
    "fortwine_scraper.pipelines.CleaningPipeline": 200,  # затем очистка
    "fortwine_scraper.pipelines.ValidationPipeline": 300,  # затем валидация
}

# Middleware для скачивания (число — приоритет; меньше = ближе к движку)
DOWNLOADER_MIDDLEWARES = {
    # Ротация прокси из ROTATING_PROXY_LIST
    "rotating_proxies.middlewares.RotatingProxyMiddleware": 610,
    # Детектирование банов (помечает прокси как нерабочие при ошибках)
    "rotating_proxies.middlewares.BanDetectionMiddleware": 620,
}

# Алгоритм формирования отпечатка запроса (2.7 — актуальная версия)
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"

# Реактор Twisted: asyncio-совместимый (нужен для некоторых расширений)
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

# Кодировка экспортируемых данных
FEED_EXPORT_ENCODING = "utf-8"

# Уровень логирования: DEBUG / INFO / WARNING / ERROR / CRITICAL
LOG_LEVEL = "INFO"

# Остановить паука после сбора N товаров (0 = без ограничений; для отладки)
CLOSESPIDER_ITEMCOUNT = 100
