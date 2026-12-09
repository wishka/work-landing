"""Vercel Function: заявка с сайта → сообщение в Telegram.

POST /api/lead  JSON {name, contact, type, message, website, started_at}
Переменные окружения в Vercel: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, (опц.) ALLOWED_ORIGINS.
Только стандартная библиотека — без зависимостей и холодного старта на установку пакетов.
"""

from __future__ import annotations

import html
import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

MAX_BODY = 16 * 1024
LIMITS = {"name": 120, "contact": 160, "type": 60, "message": 3000, "lang": 5}
MIN_FILL_SECONDS = 3  # боты отправляют форму мгновенно


class ValidationError(ValueError):
    pass


def validate(data: dict, now: float | None = None) -> dict:
    """Проверяет и нормализует заявку. Бросает ValidationError с текстом для пользователя."""
    if not isinstance(data, dict):
        raise ValidationError("bad payload")
    # honeypot: скрытое поле, которое заполняют только боты
    if str(data.get("website") or "").strip():
        raise ValidationError("spam")
    started = data.get("started_at")
    if isinstance(started, (int, float)) and started > 0:
        if (now or time.time()) - started / 1000 < MIN_FILL_SECONDS:
            raise ValidationError("spam")

    clean = {}
    for field, limit in LIMITS.items():
        value = " ".join(str(data.get(field) or "").split()) if field != "message" else str(data.get(field) or "").strip()
        if len(value) > limit:
            raise ValidationError(f"{field}: слишком длинно")
        clean[field] = value
    for required in ("name", "contact", "message"):
        if not clean[required]:
            raise ValidationError(f"{required}: заполните поле")
    return clean


def render(lead: dict) -> str:
    e = html.escape
    return (
        "<b>Новая заявка с сайта</b>\n"
        f"<b>Формат:</b> {e(lead['type'] or '—')}\n"
        f"<b>Язык сайта:</b> {e(lead['lang'] or 'ru')}\n"
        f"<b>Имя:</b> {e(lead['name'])}\n"
        f"<b>Контакт:</b> {e(lead['contact'])}\n\n"
        f"{e(lead['message'])}"
    )


def send_telegram(text: str, token: str, chat_id: str, timeout: float = 8.0) -> None:
    body = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description", "telegram error"))


class handler(BaseHTTPRequestHandler):  # noqa: N801 — имя класса требует Vercel
    def _cors(self) -> None:
        allowed = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
        origin = self.headers.get("Origin", "")
        if allowed and origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        self._json(405, {"ok": False, "error": "use POST"})

    def do_POST(self) -> None:  # noqa: N802
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID")
        if not token or not chat_id:
            self._json(503, {"ok": False, "error": "not configured"})
            return

        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            self._json(413 if length > MAX_BODY else 400, {"ok": False, "error": "bad size"})
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            lead = validate(data)
        except ValidationError as exc:
            if str(exc) == "spam":
                # боту отвечаем «успехом», чтобы он не подбирал обход
                self._json(200, {"ok": True})
            else:
                self._json(422, {"ok": False, "error": str(exc)})
            return
        except (ValueError, UnicodeDecodeError):
            self._json(400, {"ok": False, "error": "invalid json"})
            return

        try:
            send_telegram(render(lead), token, chat_id)
        except (urllib.error.URLError, RuntimeError, TimeoutError) as exc:
            print(f"telegram send failed: {exc}")  # попадёт в логи Vercel, токен не логируем
            self._json(502, {"ok": False, "error": "delivery failed"})
            return
        self._json(200, {"ok": True})
