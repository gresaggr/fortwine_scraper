FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/output

# По умолчанию запускаем паука; параметры можно переопределить при `docker run`
CMD ["scrapy", "crawl", "fortwine", "-o", "/app/output/wines.json"]
