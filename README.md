# kancev.data — личный сайт

Статический сайт на трёх языках (русский, английский, японский) из 5 страниц и одна функция на Python для Vercel.
Адрес: https://prismx.ru (хостинг — Timeweb Cloud Apps; старый адрес на Vercel переадресует сюда)

## Как править

Содержимое страниц — в `src/pages/<ru|en|ja>/<страница>.html`; в начале файла блок с `title` и `description`.
Шапка, меню, переключатель языков, подвал и все SEO-теги собираются из одного шаблона:

```bash
python3 tools/build.py          # пересобрать index.html, en/*, ja/*, sitemap.xml, robots.txt
python3 tools/build.py --check  # проверить, что собранное актуально
```

Готовые HTML лежат в репозитории, поэтому Vercel ничего не собирает. Правите `src/` → запускаете сборку → коммитите оба.
Адрес сайта для canonical, hreflang и sitemap задан в `tools/build.py` (`SITE`): поменяйте его, если подключите свой домен.

| Файл | Что это |
|---|---|
| `index.html` | О себе: опыт, навыки, стек |
| `projects.html` | Проекты с фильтром по тегам |
| `demo.html` | Живой дашборд по проекту [moex-dwh](https://github.com/wishka/moex-dwh) |
| `pricing.html` | Форматы работы, цены, гарантии, FAQ |
| `contacts.html` | Контакты и форма заявки |
| `api/lead.py` | Vercel Function: заявка из формы → сообщение в Telegram |
| `en/`, `ja/` | Английская и японская версии тех же страниц |
| `sitemap.xml`, `robots.txt`, `og.png`, `favicon.svg`, `404.html` | Для поисковиков и превью ссылок |

Стили — `css/style.css`, скрипты — `js/main.js` (общие) и `js/demo.js` (дашборд).

## Локальный просмотр

```bash
python3 -m http.server 8000      # http://localhost:8000
```

Без Vercel форма не найдёт `/api/lead` и откроет почтовый клиент с готовым письмом — это запасной путь.
Чтобы проверить функцию локально: `npm i -g vercel && vercel dev`.

## Деплой на Timeweb Cloud (Apps, из Dockerfile)

В корне лежит `Dockerfile`: один контейнер раздаёт сайт и обрабатывает заявки (`server/app.py` + та же `api/lead.py`, без зависимостей).

1. **Apps → Создать → Dockerfile**, подключить GitHub-репозиторий `work-landing`, ветка `main`, автодеплой включён.
2. Переменные окружения: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
3. Порт берётся из `EXPOSE 8080`, отдельно указывать не нужно. Проверка живости: `/healthz`.
4. После деплоя: **Домены** приложения → добавить свой домен (и `www`), в DNS домена — запись, которую покажет панель. SSL Let's Encrypt выпускается автоматически.
5. Поменять `SITE` в `tools/build.py` на новый адрес, `python3 tools/build.py`, закоммитить.

Локально так же: `docker build -t site . && docker run -p 8080:8080 -e TELEGRAM_BOT_TOKEN=… -e TELEGRAM_CHAT_ID=… site`
или без Docker: `PUBLIC_DIR=. python3 server/app.py`.

## Деплой на Vercel

1. Запушить репозиторий на GitHub и импортировать его на [vercel.com/new](https://vercel.com/new). Framework Preset — **Other**, сборка не нужна.
2. Создать Telegram-бота: написать [@BotFather](https://t.me/BotFather) → `/newbot` → получить токен.
3. Написать своему боту любое сообщение, затем открыть
   `https://api.telegram.org/bot<ТОКЕН>/getUpdates` и взять `message.chat.id`.
4. В Vercel: **Project → Settings → Environment Variables**:
   - `TELEGRAM_BOT_TOKEN` — токен бота;
   - `TELEGRAM_CHAT_ID` — ваш chat id.
5. **Deployments → Redeploy**, чтобы функция увидела переменные. Отправить тестовую заявку с сайта.

Защита от спама: скрытое поле-ловушка и минимальное время заполнения формы (3 секунды). Ботам функция отвечает «успехом», чтобы они не подбирали обход. Тексты экранируются перед отправкой в Telegram, длина полей ограничена.

Если сайт будет на другом домене, чем функция, перечислите разрешённые адреса в `ALLOWED_ORIGINS` через запятую.

## Демо-дашборд

`demo.html` читает JSON из `https://wishka.github.io/moex-dwh/data/`. Его каждый торговый день публикует workflow `pipeline` в репозитории moex-dwh. Пока пайплайн ни разу не запускался, страница показывает заглушку.

Посмотреть дашборд на локальных данных: `demo.html?data=/путь/к/data/`.

## Тесты

```bash
python3 -m pytest -q tests
```

## Что поправить перед публикацией

- **Цены** в `pricing.html` — ориентиры, замените на свои.
- **Гарантии** — оставьте только те, что готовы давать.
- Если есть Telegram или LinkedIn для связи — добавьте в `contacts.html`.
