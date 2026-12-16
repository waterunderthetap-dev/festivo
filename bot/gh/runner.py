"""Бот Festivo для GitHub Actions: без сервера, без базы, без сторонних сервисов.

Как это работает:
  • workflow запускает этот файл и держит его до 5 часов;
  • внутри — long polling Telegram (getUpdates с таймаутом), поэтому ответы
    приходят сразу, а не «когда-нибудь»;
  • события и настройки читаются из data/*.json прямо из репозитория;
  • заказы живут в сообщениях Telegram: подтверждение и билет собираются из
    callback-данных, поэтому состояние переживает перезапуск процесса.

Запуск:  BOT_TOKEN=... WEBAPP_URL=https://user.github.io/repo/ python bot/gh/runner.py
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.gh import data_store  # noqa: E402
from bot.gh.github_api import GithubError, Repo  # noqa: E402

API = "https://api.telegram.org/bot{token}/{method}"
DATA = Path(os.getenv("DATA_DIR") or ROOT / "data")
LANGS = ("ru", "uz", "en")

# ------------------------------------------------------------------ настройки

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBAPP_URL = (os.getenv("WEBAPP_URL") or "").rstrip("/")
TICKET_SECRET = os.getenv("TICKET_SECRET") or "festivo-github-secret"
CHANNELS: list[dict] = json.loads(os.getenv("CHANNELS") or "[]")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "")
REPO = Repo(GITHUB_TOKEN, GITHUB_REPOSITORY)
OWNERS = {int(x) for x in re.findall(r"\d+", os.getenv("OWNER_IDS", ""))}
ADMINS = {int(x) for x in re.findall(r"\d+", os.getenv("ADMIN_IDS", ""))}
GROUP_URL = os.getenv("GROUP_URL", "")
SUBSCRIPTION_GATE = os.getenv("SUBSCRIPTION_GATE", "true").lower() != "false"

# ------------------------------------------------------------------ тексты

TEXTS: dict[str, dict[str, str]] = {
    "ru": {
        "hello": "Привет, {name}!{handle} 👋\n\nЯ тебя помню — билеты приходят прямо в этот чат.",
        "open": "Открыть Festivo",
        "group": "💬 Наша группа",
        "sub_required": "Чтобы открыть приложение, подпишитесь на канал. Это одно нажатие и бесплатно.",
        "sub_ok": "Готово! Теперь можно открыть приложение 👇",
        "sub_not_yet": "Пока не вижу подписку. Подпишитесь и нажмите «Проверить» ещё раз.",
        "check": "Проверить",
        "no_group": "Ссылка на группу пока не настроена.",
        "order_new": "Заказ #{id}\n\n{event}\n{qty} шт. · {total}\n\nПереведите сумму на карту:\n<code>{card}</code>\n{holder}\n\nПотом нажмите «Я оплатил».",
        "paid_btn": "Я оплатил",
        "paid_sent": "Спасибо! Передал оплату на проверку — билет придёт сюда же.",
        "ticket": "🎟 <b>{event}</b>\n{qty} шт.\n\nКод билета:\n<code>{code}</code>\n\nПокажите QR на входе.",
        "admin_new": "💰 Оплата заказа #{id}\n{event} · {qty} шт.\nПользователь: {user}",
        "confirm": "Подтвердить",
        "reject": "Отклонить",
        "confirmed": "Оплата подтверждена, билет отправлен.",
        "rejected": "Заказ отклонён.",
        "checked_ok": "✅ Билет действителен. Заказ #{id}",
        "checked_bad": "❌ Код не найден.",
        "help": "/start — открыть Festivo\n/group — наша группа\n/myid — ваш Telegram ID\n\nНапишите вопрос — админ ответит здесь.",
        "support": "✉️ Сообщение от {user}:\n\n{text}",
        "support_ok": "Передал администратору, ответит здесь.",
        "event_gone": "Это событие больше не продаётся.",
    },
    "uz": {
        "hello": "Salom, {name}!{handle} 👋\n\nSizni taniyman — chiptalar shu chatga keladi.",
        "open": "Festivo'ni ochish",
        "group": "💬 Bizning guruh",
        "sub_required": "Ilovani ochish uchun kanalga obuna bo'ling. Bir marta va bepul.",
        "sub_ok": "Tayyor! Endi ilovani ochish mumkin 👇",
        "sub_not_yet": "Obunani ko'rmayapman. Obuna bo'lib, «Tekshirish»ni yana bosing.",
        "check": "Tekshirish",
        "no_group": "Guruh havolasi hali sozlanmagan.",
        "order_new": "Buyurtma #{id}\n\n{event}\n{qty} dona · {total}\n\nSummani kartaga o'tkazing:\n<code>{card}</code>\n{holder}\n\nKeyin «To'ladim» tugmasini bosing.",
        "paid_btn": "To'ladim",
        "paid_sent": "Rahmat! To'lovni tekshirishga yubordim — chipta shu chatga keladi.",
        "ticket": "🎟 <b>{event}</b>\n{qty} dona\n\nChipta kodi:\n<code>{code}</code>\n\nKirishda QR-ni ko'rsating.",
        "admin_new": "💰 #{id} to'lovi\n{event} · {qty} dona\nFoydalanuvchi: {user}",
        "confirm": "Tasdiqlash",
        "reject": "Rad etish",
        "confirmed": "To'lov tasdiqlandi, chipta yuborildi.",
        "rejected": "Buyurtma rad etildi.",
        "checked_ok": "✅ Chipta haqiqiy. Buyurtma #{id}",
        "checked_bad": "❌ Kod topilmadi.",
        "help": "/start — Festivo'ni ochish\n/group — bizning guruh\n/myid — Telegram ID\n\nSavolingizni yozing — administrator shu yerda javob beradi.",
        "support": "✉️ {user} xabari:\n\n{text}",
        "support_ok": "Administratorga yubordim, shu yerda javob beradi.",
        "event_gone": "Bu tadbir endi sotilmaydi.",
    },
    "en": {
        "hello": "Hi, {name}!{handle} 👋\n\nI remember you — tickets land in this chat.",
        "open": "Open Festivo",
        "group": "💬 Our group",
        "sub_required": "Subscribe to the channel to open the app. One tap, free.",
        "sub_ok": "Done! You can open the app now 👇",
        "sub_not_yet": "I can't see the subscription yet. Subscribe and tap Check again.",
        "check": "Check",
        "no_group": "Group link is not set yet.",
        "order_new": "Order #{id}\n\n{event}\n{qty} pcs · {total}\n\nTransfer to the card:\n<code>{card}</code>\n{holder}\n\nThen tap “I paid”.",
        "paid_btn": "I paid",
        "paid_sent": "Thanks! Sent for review — the ticket will arrive here.",
        "ticket": "🎟 <b>{event}</b>\n{qty} pcs\n\nTicket code:\n<code>{code}</code>\n\nShow the QR at the entrance.",
        "admin_new": "💰 Payment for #{id}\n{event} · {qty} pcs\nUser: {user}",
        "confirm": "Confirm",
        "reject": "Reject",
        "confirmed": "Payment confirmed, ticket sent.",
        "rejected": "Order rejected.",
        "checked_ok": "✅ Ticket is valid. Order #{id}",
        "checked_bad": "❌ Code not found.",
        "help": "/start — open Festivo\n/group — our group\n/myid — your Telegram ID\n\nAsk a question — an admin replies here.",
        "support": "✉️ Message from {user}:\n\n{text}",
        "support_ok": "Passed to the admin, the answer comes here.",
        "event_gone": "This event is no longer on sale.",
    },
}


def lang_of(code: str | None) -> str:
    code = (code or "").lower()
    if code.startswith("ru"):
        return "ru"
    if code.startswith("en"):
        return "en"
    return "uz" if code.startswith("uz") or not code else "ru"


def t(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["ru"]).get(key, TEXTS["ru"].get(key, key))


# ------------------------------------------------------------------ данные

def load_events() -> list[dict]:
    try:
        return json.loads((DATA / "events.json").read_text(encoding="utf-8"))
    except Exception:
        return []


def load_settings() -> dict:
    try:
        return json.loads((DATA / "settings.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def pick(dict_: dict | None, lang: str) -> str:
    dict_ = dict_ or {}
    return dict_.get(lang) or dict_.get("ru") or dict_.get("uz") or dict_.get("en") or ""


def money(amount: int, currency: str = "UZS") -> str:
    return f"{amount:,}".replace(",", " ") + f" {currency}"


def find_event(event_id: int) -> dict | None:
    return next((e for e in load_events() if e.get("id") == event_id and e.get("status") == "published"), None)


# ------------------------------------------------------------------ заказы

def parse_order_payload(payload: str) -> tuple[int, list[tuple[int, int]]] | None:
    """o3-1x2_4x1 → (3, [(1, 2), (4, 1)])."""
    match = re.fullmatch(r"o(\d+)-((?:\d+x\d+_?)+)", payload or "")
    if not match:
        return None
    event_id = int(match.group(1))
    items: list[tuple[int, int]] = []
    for chunk in match.group(2).strip("_").split("_"):
        if "x" not in chunk:
            continue
        type_id, qty = chunk.split("x", 1)
        if qty.isdigit() and int(qty) > 0:
            items.append((int(type_id), min(int(qty), 10)))
    return (event_id, items) if items else None


def order_total(event: dict, items: list[tuple[int, int]]) -> tuple[int, int]:
    """Сумма и количество мест по актуальным ценам из data/events.json."""
    types = {t_["id"]: t_ for t_ in event.get("ticket_types", []) if t_.get("is_active")}
    total = 0
    qty = 0
    for type_id, count in items:
        ticket_type = types.get(type_id)
        if not ticket_type:
            continue
        available = min(count, int(ticket_type.get("available") or 0))
        total += int(ticket_type.get("price") or 0) * available
        qty += available
    return total, qty


def make_order_id() -> str:
    return base64.b32encode(int(time.time()).to_bytes(5, "big")).decode().rstrip("=").lower()


def ticket_code(order_id: str) -> str:
    digest = hmac.new(TICKET_SECRET.encode(), order_id.encode(), hashlib.sha256).digest()
    return f"{order_id.upper()}-{base64.b32encode(digest).decode()[:6]}"


def verify_ticket_code(code: str) -> str | None:
    """Возвращает id заказа, если подпись сходится."""
    match = re.fullmatch(r"([A-Z0-9]+)-([A-Z2-7]{6})", (code or "").strip().upper())
    if not match:
        return None
    order_id = match.group(1).lower()
    return order_id if ticket_code(order_id).upper() == (code or "").strip().upper() else None


# ------------------------------------------------------------------ Telegram

class Bot:
    def __init__(self) -> None:
        self.client = httpx.Client(timeout=70)

    def call(self, method: str, payload: dict | None = None) -> dict:
        try:
            response = self.client.post(API.format(token=BOT_TOKEN, method=method), json=payload or {})
            return response.json()
        except Exception as exc:
            print(f"telegram {method}: {exc}", flush=True)
            return {"ok": False, "description": str(exc)}

    def send(self, chat_id: int, text: str, keyboard: dict | None = None) -> dict:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if keyboard:
            payload["reply_markup"] = keyboard
        return self.call("sendMessage", payload)

    def answer(self, callback_id: str, text: str = "", alert: bool = False) -> None:
        self.call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text, "show_alert": alert})


def app_button(lang: str) -> dict:
    rows = []
    if WEBAPP_URL.startswith("https://"):
        rows.append([{"text": t(lang, "open"), "web_app": {"url": WEBAPP_URL}}])
    if GROUP_URL:
        rows.append([{"text": t(lang, "group"), "url": GROUP_URL}])
    return {"inline_keyboard": rows} if rows else {}


def gate(bot: Bot, user_id: int, lang: str) -> dict | None:
    """Клавиатура подписки, если человек не подписан. None — можно пускать."""
    if not SUBSCRIPTION_GATE or not CHANNELS:
        return None
    rows, missing = [], False
    for channel in CHANNELS:
        username = str(channel.get("username", "")).lstrip("@")
        if not username:
            continue
        result = bot.call("getChatMember", {"chat_id": f"@{username}", "user_id": user_id})
        joined = None
        if result.get("ok"):
            status = (result.get("result") or {}).get("status", "")
            payload = result.get("result") or {}
            joined = payload.get("is_member") if status == "restricted" else status in {"creator", "administrator", "member"}
        if joined is False:
            missing = True
        rows.append([{"text": f"➡️ {channel.get('title') or username}", "url": channel.get("url") or f"https://t.me/{username}"}])
    if not missing:
        return None
    rows.append([{"text": t(lang, "check"), "callback_data": "check_sub"}])
    return {"inline_keyboard": rows}


# ------------------------------------------------------------------ обработчики

def handle_start(bot: Bot, message: dict) -> None:
    user = message.get("from") or {}
    chat_id = message["chat"]["id"]
    lang = lang_of(user.get("language_code"))
    name = (user.get("first_name") or "").strip() or "friend"
    handle = f" (@{user['username']})" if user.get("username") else ""
    payload = (message.get("text") or "").split(maxsplit=1)
    arg = payload[1].strip() if len(payload) > 1 else ""

    blocked = gate(bot, user["id"], lang)
    if blocked:
        bot.send(chat_id, t(lang, "sub_required"), blocked)
        return

    if arg.startswith("o"):
        parsed = parse_order_payload(arg)
        if parsed:
            event_id, items = parsed
            event = find_event(event_id)
            if not event:
                bot.send(chat_id, t(lang, "event_gone"))
                return
            total, qty = order_total(event, items)
            if qty <= 0:
                bot.send(chat_id, t(lang, "event_gone"))
                return
            settings = load_settings()
            order_id = make_order_id()
            text = t(lang, "order_new").format(
                id=order_id.upper(),
                event=pick(event.get("title"), lang),
                qty=qty,
                total=money(total, event.get("currency") or "UZS"),
                card=settings.get("card_number") or "—",
                holder=settings.get("card_holder") or "",
            )
            bot.send(
                chat_id,
                text,
                {
                    "inline_keyboard": [
                        [
                            {
                                "text": t(lang, "paid_btn"),
                                "callback_data": f"p:{order_id}:{event_id}:{qty}:{user['id']}:{lang}",
                            }
                        ]
                    ]
                },
            )
            return

    bot.send(chat_id, t(lang, "hello").format(name=name, handle=handle), app_button(lang))


def handle_callback(bot: Bot, call: dict) -> None:
    data = call.get("data") or ""
    user = call.get("from") or {}
    lang = lang_of(user.get("language_code"))
    chat_id = (call.get("message") or {}).get("chat", {}).get("id")
    is_admin = user.get("id") in (OWNERS | ADMINS)

    if data == "check_sub":
        if gate(bot, user["id"], lang) is None:
            bot.answer(call["id"])
            bot.send(chat_id, t(lang, "sub_ok"), app_button(lang))
        else:
            bot.answer(call["id"], t(lang, "sub_not_yet"), alert=True)
        return

    if data.startswith("p:"):
        parts = (data.split(":") + ["", "", "", "", ""])[:6]
        _, order_id, event_id, qty, buyer_id, buyer_lang = parts
        bot.answer(call["id"], t(lang, "paid_sent"))
        event = find_event(int(event_id)) if event_id.isdigit() else None
        if not event:
            return
        summary = t(lang, "admin_new").format(
            id=order_id.upper(),
            event=pick(event.get("title"), lang),
            qty=qty,
            user=f"{user.get('first_name', '')} @{user.get('username', '')} ({user['id']})",
        )
        keyboard = {
            "inline_keyboard": [
                [
                    {
                        "text": t(lang, "confirm"),
                        "callback_data": f"c:{order_id}:{event_id}:{qty}:{buyer_id}:{buyer_lang}",
                    },
                    {"text": t(lang, "reject"), "callback_data": f"x:{order_id}"},
                ]
            ]
        }
        for admin in sorted(OWNERS | ADMINS):
            bot.send(admin, summary, keyboard)
        return

    if data.startswith("c:"):
        if not is_admin:
            bot.answer(call["id"], "—", alert=False)
            return
        parts = (data.split(":") + ["", "", "", "", ""])[:6]
        _, order_id, event_id, qty, buyer_id, buyer_lang = parts
        event = find_event(int(event_id)) if event_id.isdigit() else None
        if not event:
            bot.answer(call["id"], t(lang, "event_gone"), alert=True)
            return
        buyer_lang = buyer_lang if buyer_lang in LANGS else "ru"
        code = ticket_code(order_id)
        text = t(buyer_lang, "ticket").format(
            event=pick(event.get("title"), buyer_lang), qty=qty, code=code
        )
        bot.answer(call["id"], t(lang, "confirmed"))
        if buyer_id.isdigit():
            bot.send(int(buyer_id), text)
        bot.send(chat_id, f"✅ {t(lang, 'confirmed')} → {buyer_id}")
        return

    if data.startswith("x:"):
        if is_admin:
            bot.answer(call["id"], t(lang, "rejected"))
        return


def handle_message(bot: Bot, message: dict) -> None:
    text = (message.get("text") or "").strip()
    user = message.get("from") or {}
    chat_id = message["chat"]["id"]
    lang = lang_of(user.get("language_code"))

    if text.startswith("/start"):
        handle_start(bot, message)
        return
    if text.startswith("/myid"):
        bot.send(chat_id, f"<code>{user.get('id')}</code>")
        return
    if text.startswith("/group"):
        bot.send(chat_id, t(lang, "no_group") if not GROUP_URL else "👇", {"inline_keyboard": [[{"text": t(lang, "group"), "url": GROUP_URL}]]} if GROUP_URL else None)
        return
    if text.startswith("/help"):
        bot.send(chat_id, t(lang, "help"))
        return
    if text.startswith("/admin"):
        if user.get("id") not in (OWNERS | ADMINS):
            bot.send(chat_id, "Нет доступа к админке.")
            return
        url = f"{WEBAPP_URL}/?tab=admin" if WEBAPP_URL else ""
        if not url.startswith("https://"):
            bot.send(chat_id, "Приложение ещё не подключено.")
            return
        bot.send(chat_id, "Админка Festivo 👇", {"inline_keyboard": [[{"text": "Открыть админку", "web_app": {"url": url}}]]})
        return
    if text.startswith("/check"):
        code = text.split(maxsplit=1)[1] if len(text.split()) > 1 else ""
        order_id = verify_ticket_code(code)
        if not order_id:
            bot.send(chat_id, t(lang, "checked_bad"))
        else:
            bot.send(chat_id, t(lang, "checked_ok").format(id=order_id.upper()))
        return

    # всё остальное — вопрос администратору
    if not text:
        return
    bot.send(chat_id, t(lang, "support_ok"))
    sender = f"{user.get('first_name', '')} @{user.get('username', '')} ({user.get('id')})"
    for admin in sorted(OWNERS | ADMINS):
        bot.send(admin, t(lang, "support").format(user=sender, text=text))


def handle_admin_data(bot: Bot, message: dict) -> None:
    """Кнопка «Сохранить» в админке Mini App: правка data/*.json через бота."""
    chat_id = message["chat"]["id"]
    user = message.get("from") or {}
    if user.get("id") not in (OWNERS | ADMINS):
        bot.send(chat_id, "Нет доступа к админке.")
        return

    raw = (message.get("web_app_data") or {}).get("data") or ""
    try:
        payload = json.loads(raw)
    except Exception:
        bot.send(chat_id, "Не понял данные из приложения.")
        return
    if not isinstance(payload, dict) or not payload.get("op"):
        bot.send(chat_id, "Пустой запрос из приложения.")
        return

    if not REPO.ready:
        bot.send(chat_id, "Сохранение не настроено: нет доступа к репозиторию.")
        return

    try:
        events, _ = REPO.read_json("data/events.json")
        venues, _ = REPO.read_json("data/venues.json")
        settings, _ = REPO.read_json("data/settings.json")
        result = data_store.apply_op(
            str(payload.get("op")),
            payload,
            events or [],
            venues or [],
            settings or {},
        )
        if payload["op"].startswith("settings"):
            REPO.write_json("data/settings.json", result["settings"], "Админка: настройки")
        elif payload["op"].startswith("event"):
            REPO.write_json("data/events.json", result["events"], "Админка: события")
        else:
            REPO.write_json("data/venues.json", result["venues"], "Админка: локации")
    except data_store.PatchError as exc:
        bot.send(chat_id, f"Не сохранил: {exc}")
        return
    except GithubError as exc:
        print(f"repo: {exc}", flush=True)
        bot.send(chat_id, "Не сохранил: репозиторий недоступен. Попробуйте ещё раз.")
        return
    except Exception as exc:
        print(f"admin data: {exc}", flush=True)
        bot.send(chat_id, "Не сохранил: внутренняя ошибка.")
        return

    bot.send(chat_id, f"✅ {result['message']}\n\nПриложение обновится через минуту.")


def handle_update(bot: Bot, update: dict) -> None:
    if "message" in update:
        if (update["message"].get("web_app_data") or {}).get("data"):
            handle_admin_data(bot, update["message"])
            return
        handle_message(bot, update["message"])
    elif "callback_query" in update:
        handle_callback(bot, update["callback_query"])


def setup(bot: Bot) -> None:
    """Синяя кнопка в меню чата + команды на трёх языках."""
    if WEBAPP_URL.startswith("https://"):
        bot.call(
            "setChatMenuButton",
            {"menu_button": {"type": "web_app", "text": "Festivo", "web_app": {"url": WEBAPP_URL}}},
        )
    commands = {
        "ru": [{"command": "start", "description": "Открыть Festivo"}, {"command": "group", "description": "Наша группа"}],
        "uz": [{"command": "start", "description": "Festivo'ni ochish"}, {"command": "group", "description": "Bizning guruh"}],
        "en": [{"command": "start", "description": "Open Festivo"}, {"command": "group", "description": "Our group"}],
    }
    for lang, items in commands.items():
        bot.call("setMyCommands", {"commands": items, "language_code": lang})


def run(max_seconds: int = 0) -> None:
    bot = Bot()
    me = bot.call("getMe")
    if not me.get("ok"):
        print("Токен не принят:", me.get("description"), flush=True)
        sys.exit(1)
    print(f"бот: @{me['result']['username']} · webapp: {WEBAPP_URL or '—'}", flush=True)
    setup(bot)

    offset: int | None = None
    first_poll = True
    started = time.time()
    while True:
        if max_seconds and time.time() - started > max_seconds:
            print("время вышло, выходим", flush=True)
            return
        payload: dict[str, Any] = {"timeout": 50, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = offset
        updates = bot.call("getUpdates", payload)
        if not updates.get("ok"):
            time.sleep(5)
            continue

        batch = updates.get("result", [])
        if first_poll and batch:
            # пока бот лежал, человек мог нажать /start десять раз.
            # Отвечаем один раз на чат — по последнему сообщению.
            latest: dict[int, dict] = {}
            for update in batch:
                message = update.get("message") or (update.get("callback_query") or {}).get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                latest[chat_id] = update
            batch = sorted(latest.values(), key=lambda u: u["update_id"])
            print(f"накопилось {len(updates.get('result', []))} апдейтов, отвечаю на {len(batch)}", flush=True)
        first_poll = False

        for update in batch:
            offset = update["update_id"] + 1
            try:
                handle_update(bot, update)
            except Exception:
                traceback.print_exc()


if __name__ == "__main__":
    limit = int(os.getenv("RUN_SECONDS") or 0)
    run(limit)
