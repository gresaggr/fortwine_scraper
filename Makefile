.DEFAULT_GOAL := help

# ── Переменные ─────────────────────────────────────────────────────────────────
OUTPUT_DIR   := output
SPIDER       := fortwine
OUTPUT_FILE  := $(OUTPUT_DIR)/wines.json
IMAGE        := fortwine_scraper

# ── Справка (python для кроссплатформенного UTF-8 вывода) ─────────────────────
.PHONY: help
help:
	@python -c "print('\n  Fortwine Scraper \u2014 \u0434\u043e\u0441\u0442\u0443\u043f\u043d\u044b\u0435 \u043a\u043e\u043c\u0430\u043d\u0434\u044b:\n\n  \u041b\u043e\u043a\u0430\u043b\u044c\u043d\u044b\u0439 \u0437\u0430\u043f\u0443\u0441\u043a:\n    make install       \u0423\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u0437\u0430\u0432\u0438\u0441\u0438\u043c\u043e\u0441\u0442\u0438\n    make run           \u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c \u043f\u0430\u0443\u043a\u0430 (\u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442: output/wines.json)\n    make run-debug     \u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c \u043f\u0430\u0443\u043a\u0430 \u0441 \u043b\u0438\u043c\u0438\u0442\u043e\u043c 100 \u0442\u043e\u0432\u0430\u0440\u043e\u0432\n\n  Docker:\n    make docker-build  \u0421\u043e\u0431\u0440\u0430\u0442\u044c \u043e\u0431\u0440\u0430\u0437\n    make docker-run    \u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c \u043f\u0430\u0443\u043a\u0430 \u0432 Docker (\u0431\u0435\u0437 Tor)\n    make up            \u041f\u043e\u0434\u043d\u044f\u0442\u044c \u0432\u0441\u0451 \u0447\u0435\u0440\u0435\u0437 docker-compose (\u0441 Tor)\n    make down          \u041e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u0438 \u0443\u0434\u0430\u043b\u0438\u0442\u044c \u043a\u043e\u043d\u0442\u0435\u0439\u043d\u0435\u0440\u044b\n    make logs          \u041f\u043e\u043a\u0430\u0437\u0430\u0442\u044c \u043b\u043e\u0433\u0438 scraper-\u043a\u043e\u043d\u0442\u0435\u0439\u043d\u0435\u0440\u0430\n\n  \u0423\u0442\u0438\u043b\u0438\u0442\u044b:\n    make clean         \u0423\u0434\u0430\u043b\u0438\u0442\u044c \u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u044b \u0438 \u043a\u0435\u0448\n')"

# ── Локальный запуск ───────────────────────────────────────────────────────────
.PHONY: install
install:
	pip install -r requirements.txt

.PHONY: $(OUTPUT_DIR)
$(OUTPUT_DIR):
	python -c "import os; os.makedirs('$(OUTPUT_DIR)', exist_ok=True)"

.PHONY: run
run: $(OUTPUT_DIR)
	scrapy crawl $(SPIDER) -o $(OUTPUT_FILE)

.PHONY: run-debug
run-debug: $(OUTPUT_DIR)
	scrapy crawl $(SPIDER) -o $(OUTPUT_FILE) -s CLOSESPIDER_ITEMCOUNT=100

# ── Docker (без compose) ───────────────────────────────────────────────────────
.PHONY: docker-build
docker-build:
	docker build -t $(IMAGE) .

.PHONY: docker-run
docker-run: $(OUTPUT_DIR) docker-build
	docker run --rm -v "$(CURDIR)/$(OUTPUT_DIR):/app/output" $(IMAGE)

# ── Docker Compose (с Tor-прокси) ─────────────────────────────────────────────
.PHONY: up
up: $(OUTPUT_DIR)
	docker compose up --build

.PHONY: down
down:
	docker compose down

.PHONY: logs
logs:
	docker compose logs -f scraper

# ── Утилиты ───────────────────────────────────────────────────────────────────
.PHONY: clean
clean:
	python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ['$(OUTPUT_DIR)', '.scrapy']]"
	python -c "import os; [os.remove(os.path.join(r,f)) for r,_,fs in os.walk('.') for f in fs if f.endswith('.pyc')]"
	python -c "import shutil, os; [shutil.rmtree(os.path.join(r,d)) for r,ds,_ in os.walk('.') for d in ds if d=='__pycache__']"
