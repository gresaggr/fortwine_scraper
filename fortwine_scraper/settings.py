import os

from fortwine_scraper.env_utils import get_env_bool, get_env_float, get_env_int, get_env_list

BOT_NAME = "fortwine_scraper"

SPIDER_MODULES = ["fortwine_scraper.spiders"]
NEWSPIDER_MODULE = "fortwine_scraper.spiders"

ROBOTSTXT_OBEY = get_env_bool("ROBOTSTXT_OBEY", False)

DOWNLOAD_DELAY = get_env_float("DOWNLOAD_DELAY", 1.5)
RANDOMIZE_DOWNLOAD_DELAY = get_env_bool("RANDOMIZE_DOWNLOAD_DELAY", True)

CONCURRENT_REQUESTS = get_env_int("CONCURRENT_REQUESTS", 8)
CONCURRENT_REQUESTS_PER_DOMAIN = get_env_int("CONCURRENT_REQUESTS_PER_DOMAIN", 8)

RETRY_TIMES = get_env_int("RETRY_TIMES", 3)
RETRY_HTTP_CODES = [500, 502, 503, 504, 403, 408, 429]

# Proxies are disabled by default. Set ROTATING_PROXY_LIST to enable.
ROTATING_PROXY_LIST = get_env_list("ROTATING_PROXY_LIST", [])

USER_AGENT = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
)

FEEDS = {
    os.getenv("FEED_URI", "output/wines.json"): {
        "format": "json",
        "encoding": "utf8",
        "indent": 4,
        "overwrite": True,
    }
}

ITEM_PIPELINES = {
    "fortwine_scraper.pipelines.DeduplicatePipeline": 100,
    "fortwine_scraper.pipelines.CleaningPipeline": 200,
    "fortwine_scraper.pipelines.ValidationPipeline": 300,
}

DOWNLOADER_MIDDLEWARES = {}
if ROTATING_PROXY_LIST:
    DOWNLOADER_MIDDLEWARES = {
        "rotating_proxies.middlewares.RotatingProxyMiddleware": 610,
        "rotating_proxies.middlewares.BanDetectionMiddleware": 620,
    }

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# 0 means unlimited crawl.
CLOSESPIDER_ITEMCOUNT = get_env_int("CLOSESPIDER_ITEMCOUNT", 0)
