# Сайт для Timeweb Cloud Apps («Деплой из Dockerfile») или любого сервера с Docker.
# Внутри только собранные страницы и сервер на стандартной библиотеке Python — без зависимостей.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    PUBLIC_DIR=/app/public \
    CANONICAL_HOST=prismx.ru

WORKDIR /app

# Сервер и функция заявок
COPY server/app.py api/lead.py ./

# Только то, что должно быть видно в интернете (без src/, tools/, tests/)
# *.html в корне: страницы, 404 и файлы подтверждения Google/Яндекса
COPY *.html robots.txt sitemap.xml favicon.svg og.png ./public/
COPY css ./public/css
COPY js ./public/js
COPY fonts ./public/fonts
COPY img ./public/img
COPY en ./public/en
COPY ja ./public/ja
COPY ko ./public/ko
COPY zh ./public/zh
COPY hy ./public/hy

USER nobody
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"
CMD ["python", "app.py"]
