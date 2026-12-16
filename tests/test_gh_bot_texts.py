"""Тексты бота: все подстановки на месте, карточки собираются без ошибок."""
from __future__ import annotations

import os

os.environ.setdefault("BOT_TOKEN", "test")
os.environ.setdefault("WEBAPP_URL", "https://example.com/app")
os.environ.setdefault("CHANNELS", '[{"username": "zalatie", "title": "Золотая молодёжь"}]')
os.environ.setdefault("GROUP_URL", "https://t.me/zalatie")
os.environ.setdefault("OWNER_IDS", "8396883978")
os.environ.setdefault("ADMIN_IDS", "7958147563")

from bot.gh import runner  # noqa: E402


class Any(dict):
    """Любой ключ подстановки отдаёт заглушку: ловим только опечатки в именах."""

    def __missing__(self, key: str) -> str:
        return f"<{key}>"


def test_every_text_formats_without_missing_placeholders():
    for lang, texts in runner.TEXTS.items():
        for key, value in texts.items():
            result = value.format_map(Any())
            assert "{" not in result and "}" not in result, f"{lang}.{key}: остались фигурные скобки"


def test_brand_is_golden_youth_not_festivo():
    for lang in runner.TEXTS:
        name = runner.t(lang, "brand")
        assert "Festivo" not in name
    assert runner.t("ru", "brand") == "Золотая молодёжь"
    assert runner.t("uz", "brand") == "Oltin yoshlar"


def test_no_festivo_left_in_bot_texts():
    leftovers = [
        f"{lang}.{key}"
        for lang, texts in runner.TEXTS.items()
        for key, value in texts.items()
        if "Festivo" in value
    ]
    assert not leftovers, f"осталось старое название: {leftovers}"


def test_gate_keyboard_has_subscribe_buttons():
    keyboard = runner.channel_keyboard("ru")
    buttons = [button for row in keyboard["inline_keyboard"] for button in row]
    assert any("Подписаться" in button["text"] for button in buttons)
    assert buttons[-1]["callback_data"] == "check_sub"


def test_app_button_has_channels_entry():
    keyboard = runner.app_button("ru")
    labels = [button["text"] for row in keyboard["inline_keyboard"] for button in row]
    assert any("каналы" in label for label in labels)
    assert any("Открыть приложение" in label for label in labels)


def test_banner_exists_and_is_wide():
    import io

    from PIL import Image

    png = runner.banner_bytes()
    assert png, "нет assets/banner.png — запустите python -m scripts.make_banner"
    image = Image.open(io.BytesIO(png))
    assert image.width > image.height >= 400


class FakeBot:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str, dict | None]] = []
        self.photos: list[tuple[str, str, dict | None]] = []

    def send(self, chat_id: int, text: str, keyboard: dict | None = None) -> dict:
        self.messages.append((str(chat_id), text, keyboard))
        return {"ok": True}

    def send_photo(self, chat_id: int, png: bytes, caption: str = "", keyboard: dict | None = None) -> dict:
        self.photos.append((str(chat_id), caption, keyboard))
        return {"ok": True}

    def answer(self, callback_id: str, text: str = "", alert: bool = False) -> None:
        return None

    def call(self, method: str, payload: dict | None = None) -> dict:
        if method == "getChatMember":
            return {"ok": True, "result": {"status": "member"}}
        return {"ok": True, "result": {}}


def test_start_sends_banner_card_with_brand_and_events_count():
    bot = FakeBot()
    message = {
        "chat": {"id": 42},
        "from": {"id": 42, "first_name": "Достон", "username": "doston", "language_code": "ru"},
        "text": "/start",
    }
    runner.handle_start(bot, message)
    assert bot.photos, "приветствие должно уходить баннером"
    chat_id, caption, keyboard = bot.photos[-1]
    assert chat_id == "42"
    assert "Золотая молодёжь" in caption
    assert "Достон" in caption and "@doston" in caption
    labels = [button["text"] for row in keyboard["inline_keyboard"] for button in row]
    assert any("Открыть приложение" in label for label in labels)


def test_events_command_lists_ids():
    bot = FakeBot()
    message = {
        "chat": {"id": 1},
        "from": {"id": 8396883978, "first_name": "Owner", "language_code": "ru"},
        "text": "/events",
    }
    runner.handle_content_command(bot, message, "/events")
    text = bot.messages[-1][1]
    assert "<code>" in text
    for event in runner.load_events():
        assert str(event["id"]) in text


def test_delete_asks_for_confirmation_in_chat():
    bot = FakeBot()
    event = runner.load_events()[0]
    message = {
        "chat": {"id": 1},
        "from": {"id": 8396883978, "first_name": "Owner", "language_code": "ru"},
        "text": f"/del {event['id']}",
    }
    runner.handle_content_command(bot, message, f"/del {event['id']}")
    text, keyboard = bot.messages[-1][1], bot.messages[-1][2]
    assert "Удалить" in text
    buttons = [button for row in keyboard["inline_keyboard"] for button in row]
    assert buttons[0]["callback_data"] == f"del:{event['id']}"
    assert buttons[1]["callback_data"] == "del:no"


def test_delete_cancel_does_nothing():
    bot = FakeBot()
    call = {"id": "cb", "data": "del:no", "from": {"id": 8396883978, "language_code": "ru"},
            "message": {"chat": {"id": 1}}}
    runner.handle_callback(bot, call)
    assert "Отменено" in bot.messages[-1][1]


def test_content_commands_are_admin_only():
    bot = FakeBot()
    message = {
        "chat": {"id": 1},
        "from": {"id": 555, "first_name": "Guest", "language_code": "ru"},
        "text": "/del 1",
    }
    runner.handle_content_command(bot, message, "/del 1")
    assert "админов" in bot.messages[-1][1]


class ScanBot(FakeBot):
    """Бот для проверки сценариев сканера."""

    def __init__(self) -> None:
        super().__init__()
        self.answers: list[str] = []


def test_scanner_gets_scan_access_in_web_app_data():
    """Контролёр должен проверять билет из приложения, а не получать «нет доступа»."""
    import json as jsonlib

    os.environ["SCANNER_IDS"] = "777"
    import importlib

    reloaded = importlib.reload(runner)
    assert 777 in reloaded.SCANNERS
    bot = ScanBot()
    message = {
        "chat": {"id": 777},
        "from": {"id": 777, "first_name": "Scan", "language_code": "ru"},
        "web_app_data": {"data": jsonlib.dumps({"v": 1, "op": "scan", "code": "ABC-123456", "in": True})},
    }
    reloaded.handle_admin_data(bot, message)
    text = " ".join(m[1] for m in bot.messages)
    assert "Нет доступа" not in text
    assert "билет" in text.lower() or "код" in text.lower()


def test_scan_deep_link_reaches_bot_for_scanner():
    bot = ScanBot()
    message = {
        "chat": {"id": 777},
        "from": {"id": 777, "first_name": "Scan", "language_code": "ru"},
        "text": "/start cABC-123456",
    }
    runner.handle_start(bot, message)
    assert bot.messages, "бот должен ответить на код из ссылки"
    assert "нет доступа" not in bot.messages[-1][1].lower()


def test_scan_deep_link_is_closed_for_strangers():
    bot = ScanBot()
    message = {
        "chat": {"id": 999},
        "from": {"id": 999, "first_name": "Guest", "language_code": "ru"},
        "text": "/start iABC-123456",
    }
    runner.handle_start(bot, message)
    assert "контролёрам" in bot.messages[-1][1].lower()


def test_ticket_keyboard_opens_app_with_ticket():
    code = runner.ticket_code("abc123")
    keyboard = runner.ticket_keyboard(code, 3, 2)
    url = keyboard["inline_keyboard"][0][0]["url"]
    assert "startapp=t" in url
    assert code in url
    assert "zalatie_bot" in url
