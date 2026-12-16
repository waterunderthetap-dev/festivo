"""Режим «только GitHub»: логика бота без Telegram и без сервера."""
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

runner = importlib.import_module("bot.gh.runner")


def test_parse_order_payload():
    assert runner.parse_order_payload("o3-1x2_4x1") == (3, [(1, 2), (4, 1)])
    assert runner.parse_order_payload("o12-5x10") == (12, [(5, 10)])
    assert runner.parse_order_payload("event_3") is None
    assert runner.parse_order_payload("") is None


def test_parse_caps_quantity():
    parsed = runner.parse_order_payload("o1-2x99")
    assert parsed == (1, [(2, 10)])  # не больше 10 мест за раз


def test_order_total_uses_prices_from_data():
    event = {
        "id": 1,
        "ticket_types": [
            {"id": 1, "price": 100, "available": 5, "is_active": True},
            {"id": 2, "price": 50, "available": 0, "is_active": True},
        ],
    }
    assert runner.order_total(event, [(1, 2), (2, 1)]) == (200, 2)
    assert runner.order_total(event, [(9, 1)]) == (0, 0)


def test_ticket_code_roundtrip():
    code = runner.ticket_code("abc123")
    assert runner.verify_ticket_code(code) == "abc123"
    assert runner.verify_ticket_code(code.lower()) == "abc123"
    assert runner.verify_ticket_code("ABC123-ZZZZZZ") is None
    assert runner.verify_ticket_code("мусор") is None


def test_ticket_code_needs_secret():
    original = runner.TICKET_SECRET
    first = runner.ticket_code("order1")
    runner.TICKET_SECRET = "other-secret"
    second = runner.ticket_code("order1")
    runner.TICKET_SECRET = original
    assert first != second


def test_lang_of():
    assert runner.lang_of("ru-RU") == "ru"
    assert runner.lang_of("uz") == "uz"
    assert runner.lang_of("en") == "en"
    assert runner.lang_of(None) == "uz"


def test_gate_allows_when_telegram_cannot_check(monkeypatch):
    """Бот не админ канала → не запираем человека снаружи."""
    class FakeBot:
        def call(self, method, payload=None):
            return {"ok": False, "description": "Bad Request: chat not found"}

    monkeypatch.setattr(runner, "CHANNELS", [{"username": "zalatie", "title": "Zalatie"}])
    monkeypatch.setattr(runner, "SUBSCRIPTION_GATE", True)
    assert runner.gate(FakeBot(), 1, "ru") is None


def test_gate_blocks_when_not_member(monkeypatch):
    class FakeBot:
        def call(self, method, payload=None):
            return {"ok": True, "result": {"status": "left"}}

    monkeypatch.setattr(runner, "CHANNELS", [{"username": "zalatie", "title": "Zalatie"}])
    monkeypatch.setattr(runner, "SUBSCRIPTION_GATE", True)
    keyboard = runner.gate(FakeBot(), 1, "ru")
    assert keyboard is not None
    assert keyboard["inline_keyboard"][-1][0]["callback_data"] == "check_sub"


def test_data_files_are_valid():
    """data/*.json — единственный источник контента в режиме GitHub."""
    for name in ("events", "venues", "settings"):
        payload = json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))
        assert payload, f"data/{name}.json пустой"
    events = json.loads((ROOT / "data" / "events.json").read_text(encoding="utf-8"))
    for event in events:
        assert event["title"].get("ru") and event["title"].get("uz"), "нужны оба языка"
        assert event["starts_at"], "нужна дата"
        assert isinstance(event["ticket_types"], list)
