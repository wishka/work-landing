"""Сервер для Timeweb: статика, 404, заявки. python3 -m pytest -q tests"""

import http.client
import json
import os
import pathlib
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
os.environ["PUBLIC_DIR"] = str(ROOT)
sys.path.insert(0, str(ROOT / "server"))
import app  # noqa: E402


@pytest.fixture(scope="module")
def port():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), app.SiteHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd.server_address[1]
    httpd.shutdown()


def req(port, method, path, body=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


def test_pages(port):
    for path in ["/", "/projects.html", "/en/", "/ja/contacts.html", "/ko/", "/zh/pricing.html", "/privacy.html", "/en/privacy.html", "/hy/privacy.html", "/contract.html", "/zh/contract.html", "/hy/contract.html", "/sitemap.xml", "/css/style.css"]:
        status, headers, body = req(port, "GET", path)
        assert status == 200, path
        assert "Cache-Control" in headers


def test_dir_without_slash_redirects(port):
    status, headers, _ = req(port, "GET", "/en")
    assert status == 301 and headers["Location"].endswith("/en/")


def test_404_page_and_no_listing(port):
    status, _, body = req(port, "GET", "/nope.html")
    assert status == 404 and b"Page not found" in body
    status, _, _ = req(port, "GET", "/server/")
    assert status == 404


def test_health(port):
    assert req(port, "GET", "/healthz")[0] == 200


def test_lead_routes(port, monkeypatch, capsys):
    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(app.lead, "send_telegram", lambda text, token, chat: sent.append(text))
    body = json.dumps({"name": "Иван", "contact": "@ivan", "type": "x", "message": "привет, нужна витрина",
                       "lang": "en", "consent": "yes"}).encode()
    status, _, data = req(port, "POST", "/api/lead", body, {"Content-Type": "application/json"})
    assert status == 200 and json.loads(data)["ok"] and "привет" in sent[0] and "en" in sent[0]
    assert "@ivan" not in capsys.readouterr().out  # содержимое заявки в журнал не попадает
    no_consent = json.dumps({"contact": "@ivan", "message": "привет, нужна витрина"}).encode()
    assert req(port, "POST", "/api/lead", no_consent, {"Content-Type": "application/json"})[0] == 422
    assert req(port, "GET", "/api/lead")[0] == 405
    assert req(port, "POST", "/index.html", b"{}")[0] == 405


def test_fonts_are_local(port):
    status, headers, _ = req(port, "GET", "/fonts/inter.woff2")
    assert status == 200 and {k.lower(): v for k, v in headers.items()}["content-type"] == "font/woff2"
    for page in ["index.html", "ko/index.html", "contacts.html"]:
        html = (ROOT / page).read_text(encoding="utf-8")
        assert "googleapis" not in html and "gstatic" not in html, page


def test_log_has_no_ip(port, capsys):
    req(port, "GET", "/projects.html?utm=x")
    out = capsys.readouterr().out
    assert "127.0.0.1" not in out and "utm" not in out


def test_canonical_host_redirects(port, monkeypatch):
    monkeypatch.setattr(app, "CANONICAL_HOST", "prismx.ru")
    for host in ["www.prismx.ru", "wishka-work-landing-b578.twc1.net"]:
        status, headers, _ = req(port, "GET", "/en/pricing.html?x=1", headers={"Host": host})
        assert status == 301 and headers["Location"] == "https://prismx.ru/en/pricing.html?x=1"
    # основной домен, внутренние имена и проверка живости — без переадресации
    assert req(port, "GET", "/", headers={"Host": "prismx.ru"})[0] == 200
    assert req(port, "GET", "/", headers={"Host": "10.0.0.5:8080"})[0] == 200
    assert req(port, "GET", "/healthz", headers={"Host": "x.twc1.net"})[0] == 200
