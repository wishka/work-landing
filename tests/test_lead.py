"""Тесты функции заявок: python3 -m pytest -q tests  (из корня сайта)."""

import io
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
import lead  # noqa: E402

GOOD = {"name": "Иван", "contact": "@ivan", "type": "Аудит данных", "message": "Нужен аудит DWH", "consent": "yes"}


def test_validate_ok_and_normalizes_spaces():
    out = lead.validate({**GOOD, "name": "  Иван   Петров "})
    assert out["name"] == "Иван Петров"


@pytest.mark.parametrize("field", ["contact", "message"])
def test_required_fields(field):
    with pytest.raises(lead.ValidationError):
        lead.validate({**GOOD, field: "  "})


def test_honeypot_and_too_fast_are_spam():
    with pytest.raises(lead.ValidationError, match="spam"):
        lead.validate({**GOOD, "website": "http://spam"})
    with pytest.raises(lead.ValidationError, match="spam"):
        lead.validate({**GOOD, "started_at": time.time() * 1000})


def test_length_limit():
    with pytest.raises(lead.ValidationError):
        lead.validate({**GOOD, "message": "x" * 5000})


def test_render_escapes_html():
    text = lead.render(lead.validate({**GOOD, "name": "<b>x</b>"}))
    assert "&lt;b&gt;x&lt;/b&gt;" in text


class FakeHandler(lead.handler):
    """Гоняем обработчик без сокетов."""

    def __init__(self, body: bytes, headers: dict):
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.headers = headers
        self.status = None

    def send_response(self, code, message=None):
        self.status = code

    def send_header(self, *a):
        pass

    def end_headers(self):
        pass


def call(payload, monkeypatch, sent):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(lead, "send_telegram", lambda text, token, chat: sent.append(text))
    body = json.dumps(payload).encode()
    h = FakeHandler(body, {"Content-Length": str(len(body))})
    h.do_POST()
    return h.status, json.loads(h.wfile.getvalue())


def test_post_sends_message(monkeypatch):
    sent = []
    status, res = call(GOOD, monkeypatch, sent)
    assert status == 200 and res["ok"] and "Нужен аудит DWH" in sent[0]


def test_post_spam_is_silently_dropped(monkeypatch):
    sent = []
    status, res = call({**GOOD, "website": "x"}, monkeypatch, sent)
    assert status == 200 and res["ok"] and sent == []


def test_post_invalid_returns_422(monkeypatch):
    sent = []
    status, _ = call({**GOOD, "message": ""}, monkeypatch, sent)
    assert status == 422 and sent == []


def test_not_configured(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    h = FakeHandler(b"{}", {"Content-Length": "2"})
    h.do_POST()
    assert h.status == 503


def test_consent_required():
    with pytest.raises(lead.ValidationError, match="consent"):
        lead.validate({**GOOD, "consent": ""})


def test_name_is_optional_and_render_has_all_fields():
    out = lead.validate({**GOOD, "name": "", "channel": "WhatsApp", "when": "В течение месяца", "budget": "до 500 тыс."})
    text = lead.render(out)
    assert "WhatsApp" in text and "В течение месяца" in text and "до 500 тыс." in text
