"""Сервер сайта для Timeweb Cloud Apps (деплой из Dockerfile) или любого VPS.

Один процесс на стандартной библиотеке:
  * раздаёт собранный статический сайт из PUBLIC_DIR (по умолчанию ./public);
  * POST /api/lead — заявка из формы → Telegram (api/lead.py); заявки не сохраняются;
  * GET /healthz — проверка живости.

В журнал не пишем IP-адреса и строку запроса.

Перед ним стоит nginx платформы (TLS, сжатие), поэтому здесь только HTTP на PORT (8080).
Переменные окружения: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, (опц.) CANONICAL_HOST, PORT, PUBLIC_DIR.
"""

from __future__ import annotations

import os
import pathlib
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
for candidate in (HERE, HERE.parent / "api"):  # в контейнере lead.py лежит рядом, в репозитории — в api/
    if (candidate / "lead.py").exists():
        sys.path.insert(0, str(candidate))
        break
import lead  # noqa: E402

PUBLIC_DIR = pathlib.Path(os.environ.get("PUBLIC_DIR", HERE / "public")).resolve()
# Основной домен: на него 301-переадресуются www.* и технический *.twc1.net.
# Другие имена (внутренние проверки платформы, localhost) не трогаем — так не будет петли.
API_PATH = "/api/lead"
CANONICAL_HOST = os.environ.get("CANONICAL_HOST", "").strip().lower()

CACHE = {
    ".html": "no-cache",
    ".xml": "no-cache",
    ".txt": "no-cache",
    ".css": "public, max-age=3600",
    ".js": "public, max-age=3600",
    ".png": "public, max-age=86400",
    ".svg": "public, max-age=86400",
    ".jpg": "public, max-age=86400",
    ".webp": "public, max-age=86400",
    ".woff2": "public, max-age=31536000, immutable",
}


class SiteHandler(lead.handler, SimpleHTTPRequestHandler):
    """Статика из SimpleHTTPRequestHandler + обработчик заявок из lead.handler."""

    server_version = "kancev-site"
    sys_version = ""
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".svg": "image/svg+xml",
                      ".woff2": "font/woff2",
                      ".webp": "image/webp"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def _route(self) -> str:
        return self.path.split("?", 1)[0]

    def _redirect_host(self) -> bool:
        """www.prismx.ru и …twc1.net → https://prismx.ru с тем же путём."""
        if not CANONICAL_HOST:
            return False
        host = (self.headers.get("Host") or "").split(":", 1)[0].strip().lower()
        if host == f"www.{CANONICAL_HOST}" or host.endswith(".twc1.net"):
            self.send_response(301)
            self.send_header("Location", f"https://{CANONICAL_HOST}{self.path}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return True
        return False

    # ---------- маршруты ----------
    def do_GET(self) -> None:  # noqa: N802
        route = self._route()
        if route != "/healthz" and self._redirect_host():
            return
        if route == "/healthz":
            self._plain(200, b"ok")
        elif route == API_PATH:
            lead.handler.do_GET(self)
        else:
            SimpleHTTPRequestHandler.do_GET(self)

    def do_HEAD(self) -> None:  # noqa: N802
        if self._route() != "/healthz" and self._redirect_host():
            return
        SimpleHTTPRequestHandler.do_HEAD(self)

    def do_POST(self) -> None:  # noqa: N802
        if self._route() == API_PATH:
            lead.handler.do_POST(self)
        else:
            self.send_error(405)

    def do_OPTIONS(self) -> None:  # noqa: N802
        if self._route() == API_PATH:
            lead.handler.do_OPTIONS(self)
        else:
            self.send_error(405)

    # ---------- детали ----------
    def _plain(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def list_directory(self, path):  # без листинга каталогов
        self.send_error(404)
        return None

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "DENY")
        if self.command in ("GET", "HEAD") and self._route() != API_PATH:
            ext = pathlib.Path(self._route()).suffix or ".html"
            self.send_header("Cache-Control", CACHE.get(ext, "public, max-age=3600"))
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        """404 — своя страница, остальные ошибки — стандартные."""
        page = PUBLIC_DIR / "404.html"
        if code == 404 and self.command in ("GET", "HEAD") and page.exists():
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, fmt, *args) -> None:
        """Журнал в stdout без IP-адреса и без строки запроса (?…): только метод, путь и код ответа."""
        if self.command and getattr(self, "path", None) is not None:
            code = args[1] if len(args) > 1 else "-"
            sys.stdout.write(f"{self.command} {self._route()} {code}\n")
        else:
            sys.stdout.write("request error\n")


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    if not (PUBLIC_DIR / "index.html").exists():
        raise SystemExit(f"index.html не найден в {PUBLIC_DIR}")
    httpd = ThreadingHTTPServer(("0.0.0.0", port), SiteHandler)
    print(f"serving {PUBLIC_DIR} on :{port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
