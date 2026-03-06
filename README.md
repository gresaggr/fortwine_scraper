# Fortwine Scraper

Scrapy-паук для сбора данных о винах с [fortwine.ru](https://fortwine.ru).  
Собирает: название, год урожая, цену, объём, наличие, изображение, URL.  
Результат сохраняется в `output/wines.json`.

---

## Структура проекта

```
fortwine_scraper/
├── fortwine_scraper/
│   ├── spiders/
│   │   └── wine_spider.py   # паук
│   ├── items.py             # модель данных
│   ├── pipelines.py         # дедупликация, очистка, валидация
│   └── settings.py          # настройки Scrapy
├── output/                  # результаты (создаётся автоматически)
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── scrapy.cfg
```

---

## Запуск через командную строку

### 1. Требования

- Python 3.10+
- pip

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

или через Make:

```bash
make install
```

### 3. Запуск паука

```bash
# Полный сбор → output/wines.json
make run

# Отладочный запуск (первые 100 товаров)
make run-debug
```

Или напрямую через Scrapy:

```bash
# Полный сбор
scrapy crawl fortwine -o output/wines.json

# С ограничением количества товаров
scrapy crawl fortwine -o output/wines.json -s CLOSESPIDER_ITEMCOUNT=100

# Переопределить любой параметр settings.py через -s
scrapy crawl fortwine -o output/wines.json -s DOWNLOAD_DELAY=2 -s LOG_LEVEL=DEBUG
```

> **Примечание про прокси.** По умолчанию в `settings.py` указан Tor-ротатор на `127.0.0.1:9000`.  
> Если вы не используете прокси, закомментируйте `ROTATING_PROXY_LIST` и блок  
> `DOWNLOADER_MIDDLEWARES` в `settings.py` перед локальным запуском.

---

## Запуск через Docker

### Вариант А — только паук (без Tor-прокси)

Подходит если прокси не нужен или вы используете собственный.

```bash
# Собрать образ и запустить
make docker-run

# Вручную
docker build -t fortwine_scraper .
docker run --rm -v "$(pwd)/output:/app/output" fortwine_scraper
```

Результат появится в `./output/wines.json` на хосте.

---

### Вариант Б — паук + Tor-ротатор через Docker Compose

Поднимает два контейнера: `tor-proxy` (пул Tor-цепочек через HAProxy) и `scraper`.

#### Требования

- Docker Engine 24+
- Docker Compose v2 (`docker compose`, не `docker-compose`)

#### Запуск

```bash
# Собрать образы и запустить всё
make up

# Эквивалент вручную
docker compose up --build
```

Паук автоматически подключается к `tor-proxy:9000` внутри Docker-сети.  
Результат сохраняется в `./output/wines.json`.

#### Просмотр логов

```bash
make logs

# Вручную
docker compose logs -f scraper
```

#### Остановка

```bash
make down
```

---

## Все команды Make

| Команда | Описание |
|---|---|
| `make install` | Установить Python-зависимости |
| `make run` | Полный сбор локально |
| `make run-debug` | Сбор первых 100 товаров (отладка) |
| `make docker-build` | Собрать Docker-образ |
| `make docker-run` | Запустить паука в Docker (без Tor) |
| `make up` | Поднять паука + Tor через docker-compose |
| `make down` | Остановить контейнеры |
| `make logs` | Логи scraper-контейнера в реальном времени |
| `make clean` | Удалить `output/`, `.scrapy/`, кеш Python |

---

## Формат результата

Файл `output/wines.json` — массив объектов:

```json
[
    {
        "url": "https://fortwine.ru/product/chateau-example-2022/",
        "name": "Chateau Example",
        "vintage": "2022",
        "availability": "в наличии",
        "image_url": "https://fortwine.ru/upload/example.jpg",
        "price": 2490.0,
        "currency": "RUB",
        "volume": "750ml",
        "min_order_qty": 1
    }
]
```

---

## Настройки

Ключевые параметры в `fortwine_scraper/settings.py`:

| Параметр | Значение по умолчанию | Описание |
|---|---|---|
| `DOWNLOAD_DELAY` | `1.5` | Задержка между запросами (сек) |
| `CONCURRENT_REQUESTS_PER_DOMAIN` | `8` | Параллельных запросов к домену |
| `RETRY_TIMES` | `3` | Число повторных попыток при ошибке |
| `CLOSESPIDER_ITEMCOUNT` | `0` | Лимит товаров (0 = без лимита) |
| `ROTATING_PROXY_LIST` | `admin:admin@127.0.0.1:9000` | Список прокси |
| `LOG_LEVEL` | `INFO` | Уровень логирования |
