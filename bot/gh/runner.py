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
from datetime import datetime, timezone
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

from bot.gh import data_store, ticket_image, tickets  # noqa: E402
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
# заказы и имена покупателей лежат в отдельной ветке: она не публикуется на сайт
PRIVATE = Repo(GITHUB_TOKEN, os.getenv("PRIVATE_REPOSITORY") or GITHUB_REPOSITORY,
               branch="main" if os.getenv("PRIVATE_REPOSITORY") else "private-data")
_private_ready = False


def private_repo() -> Repo:
    global _private_ready
    if not _private_ready and PRIVATE.ready:
        if PRIVATE.branch != "main":
            PRIVATE.ensure_branch(PRIVATE.branch)
        _private_ready = True
    return PRIVATE
OWNERS = {int(x) for x in re.findall(r"\d+", os.getenv("OWNER_IDS", ""))}
ADMINS = {int(x) for x in re.findall(r"\d+", os.getenv("ADMIN_IDS", ""))}
SCANNERS = {int(x) for x in re.findall(r"\d+", os.getenv("SCANNER_IDS", ""))}
GROUP_URL = os.getenv("GROUP_URL", "")
SUBSCRIPTION_GATE = os.getenv("SUBSCRIPTION_GATE", "true").lower() != "false"

# ------------------------------------------------------------------ тексты

TEXTS: dict[str, dict[str, str]] = {
    "ru": {
        "brand": "Золотая молодёжь",
        "tagline": "Билеты на фестивали и концерты",
        "hello": "<b>{brand}</b>\n<i>{tagline}</i>\n\nПривет, <b>{name}</b>!{handle}\n\n<blockquote>Выбираете событие в приложении, оплачиваете картой — QR-билет приходит сюда, в этот чат.</blockquote>{stats}",
        "stats": "\n\n🎫 Сейчас в продаже: <b>{count}</b>",
        "open": "🎟 Открыть приложение",
        "channels": "📣 Наши каналы",
        "channels_title": "<b>{brand}</b>\n\nПодпишитесь на каналы — там анонсы и розыгрыши билетов:",
        "group": "💬 Наша группа",
        "sub_required": "<b>{brand}</b>\n<i>{tagline}</i>\n\nЧтобы открыть приложение, подпишитесь на наши каналы. Бесплатно и в один тап:",
        "sub_ok": "✅ Подписка есть — добро пожаловать!",
        "sub_not_yet": "Пока не вижу подписку. Подпишитесь и нажмите «Я подписался».",
        "check": "✅ Я подписался",
        "sub_each": "Подписаться",
        "no_group": "Ссылка на группу пока не настроена.",
        "order_new": "<b>Заказ #{id}</b>\n\n<blockquote>{event}\n{qty} мест · <b>{total}</b></blockquote>\n\nПеревод на карту:\n<code>{card}</code>\n{holder}\n\nПосле оплаты нажмите кнопку — билет придёт сюда же.",
        "paid_btn": "✅ Я оплатил",
        "paid_sent": "Спасибо! Оплата на проверке — билет придёт в этот чат.",
        "ticket": "🎟 <b>{event}</b>\n{qty} мест\n\nКод билета:\n<code>{code}</code>\n\nПокажите QR на входе.",
        "admin_new": "💰 <b>Оплата заказа #{id}</b>\n\n<blockquote>{event}\n{qty} мест\nПользователь: {user}</blockquote>",
        "confirm": "✅ Подтвердить",
        "reject": "✖️ Отклонить",
        "confirmed": "Оплата подтверждена, билет отправлен.",
        "rejected": "Заказ отклонён.",
        "checked_ok": "✅ <b>Проход разрешён</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nПогашено: {took} · осталось: {left} из {qty}</blockquote>\nЗаказ <code>#{id}</code>",
        "checked_peek": "ℹ️ <b>Билет найден</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nВсего: {qty} · использовано: {used} · осталось: {left}</blockquote>\nЗаказ <code>#{id}</code>\n\nЧтобы пропустить: <code>/in {id}</code>",
        "checked_used": "⚠️ <b>Билет уже использован</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nВсе места погашены ({qty})</blockquote>\nЗаказ <code>#{id}</code>",
        "checked_bad": "❌ Код не найден. Проверьте код или отправьте <code>/check КОД</code>",
        "checked_forged": "❌ Подпись не совпала: это не наш билет.",
        "checked_noaccess": "Проверка билетов доступна владельцу, админам и контролёрам.",
        "checked_usage": "Отправьте код билета: <code>/check ABVSFBJW-XXXXXX</code>\nИли номер заказа: <code>/check ABVSFBJW</code>",
        "ticket_cap": "🎟 <b>{event}</b>\n{qty} мест · код <code>{code}</code>",
        "help": "<b>{brand}</b> — что я умею:\n\n/app — открыть приложение\n/channels — наши каналы\n/group — наша группа\n/myid — ваш Telegram ID\n\nВопрос — просто напишите здесь, админ ответит.",
        "support": "✉️ <b>Сообщение от {user}</b>\n\n<blockquote>{text}</blockquote>",
        "support_ok": "Передал администратору, ответит здесь.",
        "event_gone": "Это событие больше не продаётся.",
        "admin_events": "<b>События</b>\n\n{list}\n\nУдалить: <code>/del ID</code> · скрыть: <code>/hide ID</code> · опубликовать: <code>/publish ID</code>",
        "admin_event_row": "{mark} <code>{id}</code> · {title}\n   {status} · {when}",
        "del_ask": "Удалить событие «{title}»? Оно исчезнет из приложения.",
        "del_yes": "🗑 Удалить",
        "del_no": "Отмена",
        "del_done": "🗑 Удалено: {title}",
        "del_cancel": "Отменено, ничего не тронул.",
        "admin_only": "Эта команда только для админов.",
    },
    "uz": {
        "brand": "Oltin yoshlar",
        "tagline": "Festival va konsertlarga chiptalar",
        "hello": "<b>{brand}</b>\n<i>{tagline}</i>\n\nSalom, <b>{name}</b>!{handle}\n\n<blockquote>Ilovada tadbirni tanlaysiz, karta bilan to'laysiz — QR chipta shu chatga keladi.</blockquote>{stats}",
        "stats": "\n\n🎫 Hozir sotuvda: <b>{count}</b>",
        "open": "🎟 Ilovani ochish",
        "channels": "📣 Kanallarimiz",
        "channels_title": "<b>{brand}</b>\n\nKanallarga obuna bo'ling — e'lonlar va chipta o'yinlari:",
        "group": "💬 Bizning guruh",
        "sub_required": "<b>{brand}</b>\n<i>{tagline}</i>\n\nIlovani ochish uchun kanallarga obuna bo'ling. Bepul va bir bosishda:",
        "sub_ok": "✅ Obuna bor — xush kelibsiz!",
        "sub_not_yet": "Obunani ko'rmayapman. Obuna bo'lib, «Obuna bo'ldim»ni bosing.",
        "check": "✅ Obuna bo'ldim",
        "sub_each": "Obuna bo'lish",
        "no_group": "Guruh havolasi hali sozlanmagan.",
        "order_new": "<b>Buyurtma #{id}</b>\n\n<blockquote>{event}\n{qty} dona · <b>{total}</b></blockquote>\n\nKartaga o'tkazing:\n<code>{card}</code>\n{holder}\n\nTo'lovdan keyin tugmani bosing — chipta shu yerga keladi.",
        "paid_btn": "✅ To'ladim",
        "paid_sent": "Rahmat! To'lov tekshiruvda — chipta shu chatga keladi.",
        "ticket": "🎟 <b>{event}</b>\n{qty} dona\n\nChipta kodi:\n<code>{code}</code>\n\nKirishda QR-ni ko'rsating.",
        "admin_new": "💰 <b>#{id} to'lovi</b>\n\n<blockquote>{event}\n{qty} dona\nFoydalanuvchi: {user}</blockquote>",
        "confirm": "✅ Tasdiqlash",
        "reject": "✖️ Rad etish",
        "confirmed": "To'lov tasdiqlandi, chipta yuborildi.",
        "rejected": "Buyurtma rad etildi.",
        "checked_ok": "✅ <b>O'tish mumkin</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nBelgilandi: {took} · qolgan: {left} / {qty}</blockquote>\nBuyurtma <code>#{id}</code>",
        "checked_peek": "ℹ️ <b>Chipta topildi</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nJami: {qty} · ishlatilgan: {used} · qolgan: {left}</blockquote>\nBuyurtma <code>#{id}</code>\n\nO'tkazish uchun: <code>/in {id}</code>",
        "checked_used": "⚠️ <b>Chipta allaqachon ishlatilgan</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nBarcha joylar belgilangan ({qty})</blockquote>\nBuyurtma <code>#{id}</code>",
        "checked_bad": "❌ Kod topilmadi. Kodni tekshiring yoki <code>/check KOD</code> yuboring",
        "checked_forged": "❌ Imzo mos kelmadi: bu bizning chipta emas.",
        "checked_noaccess": "Chiptalarni tekshirish egasi, adminlar va nazoratchilar uchun.",
        "checked_usage": "Chipta kodini yuboring: <code>/check ABVSFBJW-XXXXXX</code>\nYoki buyurtma raqami: <code>/check ABVSFBJW</code>",
        "ticket_cap": "🎟 <b>{event}</b>\n{qty} dona · kod <code>{code}</code>",
        "help": "<b>{brand}</b> — nimalar qila olaman:\n\n/app — ilovani ochish\n/channels — kanallarimiz\n/group — bizning guruh\n/myid — Telegram ID\n\nSavol bo'lsa — shu yerga yozing, admin javob beradi.",
        "support": "✉️ <b>{user} xabari</b>\n\n<blockquote>{text}</blockquote>",
        "support_ok": "Administratorga yubordim, shu yerda javob beradi.",
        "event_gone": "Bu tadbir endi sotilmaydi.",
        "admin_events": "<b>Tadbirlar</b>\n\n{list}\n\nO'chirish: <code>/del ID</code> · yashirish: <code>/hide ID</code> · chop etish: <code>/publish ID</code>",
        "admin_event_row": "{mark} <code>{id}</code> · {title}\n   {status} · {when}",
        "del_ask": "«{title}» tadbiri o'chirilsinmi? Ilovadan yo'qoladi.",
        "del_yes": "🗑 O'chirish",
        "del_no": "Bekor qilish",
        "del_done": "🗑 O'chirildi: {title}",
        "del_cancel": "Bekor qilindi, hech narsa o'zgarmadi.",
        "admin_only": "Bu buyruq faqat adminlar uchun.",
    },
    "en": {
        "brand": "Golden Youth",
        "tagline": "Tickets to festivals and concerts",
        "hello": "<b>{brand}</b>\n<i>{tagline}</i>\n\nHi, <b>{name}</b>!{handle}\n\n<blockquote>Pick an event in the app, pay by card — the QR ticket lands right here in this chat.</blockquote>{stats}",
        "stats": "\n\n🎫 On sale now: <b>{count}</b>",
        "open": "🎟 Open the app",
        "channels": "📣 Our channels",
        "channels_title": "<b>{brand}</b>\n\nSubscribe to our channels for announcements and ticket giveaways:",
        "group": "💬 Our group",
        "sub_required": "<b>{brand}</b>\n<i>{tagline}</i>\n\nSubscribe to our channels to open the app. Free, one tap:",
        "sub_ok": "✅ Subscription confirmed — welcome!",
        "sub_not_yet": "I can't see the subscription yet. Subscribe and tap “I subscribed”.",
        "check": "✅ I subscribed",
        "sub_each": "Subscribe",
        "no_group": "Group link is not set yet.",
        "order_new": "<b>Order #{id}</b>\n\n<blockquote>{event}\n{qty} pcs · <b>{total}</b></blockquote>\n\nTransfer to the card:\n<code>{card}</code>\n{holder}\n\nThen tap the button — the ticket arrives here.",
        "paid_btn": "✅ I paid",
        "paid_sent": "Thanks! Payment is under review — the ticket will arrive here.",
        "ticket": "🎟 <b>{event}</b>\n{qty} pcs\n\nTicket code:\n<code>{code}</code>\n\nShow the QR at the entrance.",
        "admin_new": "💰 <b>Payment for #{id}</b>\n\n<blockquote>{event}\n{qty} pcs\nUser: {user}</blockquote>",
        "confirm": "✅ Confirm",
        "reject": "✖️ Reject",
        "confirmed": "Payment confirmed, ticket sent.",
        "rejected": "Order rejected.",
        "checked_ok": "✅ <b>Entry allowed</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nRedeemed: {took} · left: {left} of {qty}</blockquote>\nOrder <code>#{id}</code>",
        "checked_peek": "ℹ️ <b>Ticket found</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nTotal: {qty} · used: {used} · left: {left}</blockquote>\nOrder <code>#{id}</code>\n\nTo let them in: <code>/in {id}</code>",
        "checked_used": "⚠️ <b>Ticket already used</b>\n\n<blockquote>🎟 {event}\n👤 {buyer}\nAll seats redeemed ({qty})</blockquote>\nOrder <code>#{id}</code>",
        "checked_bad": "❌ Code not found. Check it or send <code>/check CODE</code>",
        "checked_forged": "❌ Signature mismatch: this is not our ticket.",
        "checked_noaccess": "Ticket checks are for the owner, admins and scanners only.",
        "checked_usage": "Send a ticket code: <code>/check ABVSFBJW-XXXXXX</code>\nOr an order number: <code>/check ABVSFBJW</code>",
        "ticket_cap": "🎟 <b>{event}</b>\n{qty} pcs · code <code>{code}</code>",
        "help": "<b>{brand}</b> — what I can do:\n\n/app — open the app\n/channels — our channels\n/group — our group\n/myid — your Telegram ID\n\nQuestions — just write here, an admin replies.",
        "support": "✉️ <b>Message from {user}</b>\n\n<blockquote>{text}</blockquote>",
        "support_ok": "Passed to the admin, the answer comes here.",
        "event_gone": "This event is no longer on sale.",
        "admin_events": "<b>Events</b>\n\n{list}\n\nDelete: <code>/del ID</code> · hide: <code>/hide ID</code> · publish: <code>/publish ID</code>",
        "admin_event_row": "{mark} <code>{id}</code> · {title}\n   {status} · {when}",
        "del_ask": "Delete the event “{title}”? It disappears from the app.",
        "del_yes": "🗑 Delete",
        "del_no": "Cancel",
        "del_done": "🗑 Deleted: {title}",
        "del_cancel": "Cancelled, nothing changed.",
        "admin_only": "This command is for admins only.",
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

    def send_photo(self, chat_id: int, png: bytes, caption: str = "", keyboard: dict | None = None) -> dict:
        try:
            data = {"chat_id": str(chat_id), "caption": caption, "parse_mode": "HTML"}
            if keyboard:
                data["reply_markup"] = json.dumps(keyboard, ensure_ascii=False)
            response = self.client.post(
                API.format(token=BOT_TOKEN, method="sendPhoto"),
                data=data,
                files={"photo": ("photo.png", png, "image/png")},
            )
            return response.json()
        except Exception as exc:
            print(f"sendPhoto: {exc}", flush=True)
            return {"ok": False, "description": str(exc)}

    def answer(self, callback_id: str, text: str = "", alert: bool = False) -> None:
        self.call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text, "show_alert": alert})


BANNER_PATH = DATA.parent / "assets" / "banner.png"


def banner_bytes() -> bytes | None:
    """Баннер рисуется скриптом scripts/make_banner.py и лежит в репозитории."""
    try:
        return BANNER_PATH.read_bytes()
    except Exception:
        return None


def ticket_keyboard(code: str, event_id: int, qty: int) -> dict | None:
    """Кнопка «Открыть в приложении»: по ней билет появляется в «Моих билетах»."""
    username = str(load_settings().get("bot_username") or "").lstrip("@")
    if not username:
        return None
    order_part = code.split("-")[0]
    payload = f"t{order_part}_{event_id}_{qty}_{code}"
    if len(payload) > 500:
        return None
    return {"inline_keyboard": [[{"text": "🎟 Открыть в приложении", "url": f"https://t.me/{username}?startapp={payload}"}]]}


def send_ticket_by_code(bot: "Bot", chat_id: int, raw_code: str, lang: str) -> None:
    """Человек просит QR ещё раз: находим заказ по коду и отправляем картинку."""
    order_id = verify_ticket_code(raw_code)
    if not order_id:
        bot.send(chat_id, t(lang, "checked_forged"))
        return
    order: dict = {}
    if REPO.ready:
        try:
            orders, _ = private_repo().read_json("data/orders.json")
            order = next((item for item in (orders or []) if str(item.get("id")) == order_id), {}) or {}
        except Exception as exc:
            print(f"ticket again: {exc}", flush=True)
    event = find_event(int(order.get("event_id") or 0)) or {}
    title = pick(event.get("title"), lang) or str(order.get("event") or "")
    qty = int(order.get("qty") or 1)
    code = ticket_code(order_id)
    try:
        png = ticket_image.render(
            title=title,
            date_text=format_when(event.get("starts_at"), lang),
            place=", ".join(x for x in (event.get("venue_name"), event.get("address")) if x),
            qty=qty, buyer=str(order.get("buyer") or ""), code=code,
            cover=event.get("cover_url"),
            qty_label={"ru": "шт.", "uz": "dona", "uz_cyrl": "дона", "en": "pcs"}.get(lang, "шт."),
            scan_hint={"ru": "Покажите QR на входе", "uz": "Kirishda QR-ni ko'rsating", "uz_cyrl": "Кириш жойида QR-ни кўрсатинг", "en": "Show the QR at the entrance"}.get(lang, ""),
        )
        bot.send_photo(chat_id, png, t(lang, "ticket_cap").format(event=title, qty=qty, code=code),
                       ticket_keyboard(code, int(event.get("id") or 0), qty))
    except Exception as exc:
        print(f"ticket image: {exc}", flush=True)
        bot.send(chat_id, t(lang, "ticket").format(event=title, qty=qty, code=code))


def send_card(bot: "Bot", chat_id: int, text: str, keyboard: dict | None = None) -> None:
    """Красивое сообщение: фото-баннер с подписью, а если баннера нет — просто текст."""
    png = banner_bytes()
    if png and len(text) <= 1024:  # у подписи к фото лимит 1024 символа
        if bot.send_photo(chat_id, png, text, keyboard).get("ok"):
            return
    bot.send(chat_id, text, keyboard)


def published_count() -> int:
    return sum(1 for event in load_events() if event.get("status") == "published")


def brand(lang: str) -> str:
    return t(lang, "brand")


def app_button(lang: str) -> dict:
    rows = []
    if WEBAPP_URL.startswith("https://"):
        rows.append([{"text": t(lang, "open"), "web_app": {"url": WEBAPP_URL}}])
    if CHANNELS:
        rows.append([{"text": t(lang, "channels"), "callback_data": "channels"}])
    if GROUP_URL:
        rows.append([{"text": t(lang, "group"), "url": GROUP_URL}])
    return {"inline_keyboard": rows} if rows else {}


def channel_keyboard(lang: str) -> dict:
    """Кнопки «Подписаться» по каналам + проверка подписки."""
    rows = []
    for channel in CHANNELS:
        username = str(channel.get("username", "")).lstrip("@")
        if not username:
            continue
        rows.append([{
            "text": f"➡️ {t(lang, 'sub_each')}: {channel.get('title') or '@' + username}",
            "url": channel.get("url") or f"https://t.me/{username}",
        }])
    if rows:
        rows.append([{"text": t(lang, "check"), "callback_data": "check_sub"}])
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

    # /start q<КОД> — пришли билет ещё раз (кнопка из приложения)
    if arg[:1] == "q" and len(arg) > 1:
        send_ticket_by_code(bot, chat_id, arg[1:], lang)
        return

    # сканер: /start c<КОД> — посмотреть, /start i<КОД> — пропустить
    if arg[:1] in {"c", "i"} and len(arg) > 1:
        if user.get("id") not in (OWNERS | ADMINS | SCANNERS):
            bot.send(chat_id, t(lang, "checked_noaccess"))
            return
        bot.send(chat_id, scan_code(arg[1:], user.get("id") or 0, lang, redeem=arg[0] == "i"))
        return

    blocked = gate(bot, user["id"], lang)
    if blocked:
        send_card(bot, chat_id, t(lang, "sub_required").format(brand=brand(lang), tagline=t(lang, "tagline")), blocked)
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

    send_card(
        bot,
        chat_id,
        t(lang, "hello").format(
            brand=brand(lang), tagline=t(lang, "tagline"), name=name, handle=handle,
            stats=t(lang, "stats").format(count=published_count()) if published_count() else "",
        ),
        app_button(lang),
    )


def handle_content_command(bot: "Bot", message: dict, text: str) -> None:
    """Просмотр и удаление событий прямо в чате: /events, /del ID, /hide ID, /publish ID."""
    user = message.get("from") or {}
    chat_id = message["chat"]["id"]
    lang = message_lang(user)
    if user.get("id") not in (OWNERS | ADMINS):
        bot.send(chat_id, t(lang, "admin_only"))
        return
    parts = text.split()
    command = parts[0]
    argument = parts[1].strip() if len(parts) > 1 else ""
    events = load_events()

    if command == "/events":
        if not events:
            bot.send(chat_id, "Событий пока нет.")
            return
        marks = {"published": "🟢", "draft": "🟡", "hidden": "⚪️"}
        rows = [
            t(lang, "admin_event_row").format(
                mark=marks.get(str(event.get("status")), "•"),
                id=event.get("id"),
                title=pick(event.get("title"), lang) or "—",
                status=str(event.get("status")),
                when=format_when(event.get("starts_at"), lang),
            )
            for event in events
        ]
        bot.send(chat_id, t(lang, "admin_events").format(list="\n\n".join(rows)))
        return

    if not argument.isdigit():
        bot.send(chat_id, "Укажите номер: <code>/del 3</code>")
        return
    event_id = int(argument)
    event = next((item for item in events if int(item.get("id") or 0) == event_id), None)
    if not event:
        bot.send(chat_id, f"Событие <code>{event_id}</code> не найдено.")
        return
    title = pick(event.get("title"), lang) or f"#{event_id}"

    if command == "/del":
        bot.send(
            chat_id,
            t(lang, "del_ask").format(title=title),
            {"inline_keyboard": [[
                {"text": t(lang, "del_yes"), "callback_data": f"del:{event_id}"},
                {"text": t(lang, "del_no"), "callback_data": "del:no"},
            ]]},
        )
        return

    status = "hidden" if command == "/hide" else "published"
    if not REPO.ready:
        bot.send(chat_id, "Не настроен доступ к репозиторию.")
        return
    try:
        stored, _ = REPO.read_json("data/events.json")
        updated, message_text = data_store.apply_op("event.status", {"id": event_id, "status": status}, stored or [], [], {})
        REPO.write_json("data/events.json", updated["events"], f"Админка: {title} → {status}")
    except Exception as exc:
        print(f"status: {exc}", flush=True)
        bot.send(chat_id, "Не получилось, попробуйте ещё раз.")
        return
    bot.send(chat_id, f"✅ {message_text}\n\nПриложение обновится через минуту.")


def handle_callback(bot: Bot, call: dict) -> None:
    data = call.get("data") or ""
    user = call.get("from") or {}
    lang = lang_of(user.get("language_code"))
    chat_id = (call.get("message") or {}).get("chat", {}).get("id")
    is_admin = user.get("id") in (OWNERS | ADMINS)

    if data == "channels":
        bot.answer(call["id"])
        bot.send(chat_id, t(lang, "channels_title").format(brand=brand(lang)), channel_keyboard(lang))
        return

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
        who = f"{user.get('first_name', '')} @{user.get('username', '')}".strip() if user.get("username") else (user.get("first_name") or str(user.get("id")))
        if REPO.ready:
            try:
                pending, _ = private_repo().read_json("data/pending.json")
                pending = pending if isinstance(pending, dict) else {}
                pending[order_id] = who
                for stale in list(pending)[:-200]:  # храним последние 200
                    pending.pop(stale, None)
                private_repo().write_json("data/pending.json", pending, f"Оплата {order_id}")
            except Exception as exc:
                print(f"pending: {exc}", flush=True)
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
        title = pick(event.get("title"), buyer_lang)
        text = t(buyer_lang, "ticket").format(event=title, qty=qty, code=code)
        bot.answer(call["id"], t(lang, "confirmed"))

        buyer_name = buyer_id
        if REPO.ready:
            try:
                pending, _ = private_repo().read_json("data/pending.json")
                if isinstance(pending, dict) and pending.get(order_id):
                    buyer_name = pending[order_id]
            except Exception:
                pass
            try:
                orders, _ = private_repo().read_json("data/orders.json")
                orders = orders if isinstance(orders, list) else []
                ticket_types = event.get("ticket_types") or []
                price = int((ticket_types[0] or {}).get("price") or 0) if ticket_types else 0
                before = len(orders)
                orders = tickets.add_order(
                    orders, order_id=order_id, event_id=int(event_id), event_title=pick(event.get("title"), "ru"),
                    qty=int(qty or 1), buyer_id=int(buyer_id) if str(buyer_id).isdigit() else 0,
                    buyer_name=str(buyer_name), code=code, amount=price * int(qty or 1),
                )
                if len(orders) != before:
                    private_repo().write_json("data/orders.json", orders, f"Заказ {order_id}")
            except Exception as exc:  # заказ важнее учёта: билет всё равно отправляем
                print(f"orders: {exc}", flush=True)

        if buyer_id.isdigit():
            try:
                png = ticket_image.render(
                    title=title,
                    date_text=format_when(event.get("starts_at"), buyer_lang),
                    place=", ".join(x for x in (event.get("venue_name"), event.get("address")) if x),
                    qty=int(qty or 1), buyer=str(buyer_name), code=code,
                    cover=event.get("cover_url"),
                    qty_label={"ru": "шт.", "uz": "dona", "uz_cyrl": "дона", "en": "pcs"}.get(buyer_lang, "шт."),
                    scan_hint={"ru": "Покажите QR на входе", "uz": "Kirishda QR-ni ko'rsating", "uz_cyrl": "Кириш жойида QR-ни кўрсатинг", "en": "Show the QR at the entrance"}.get(buyer_lang, ""),
                )
                # билет и его QR кладём в публичный репозиторий: тогда «Мои билеты»
                # в приложении показывают покупку, сделанную в чате бота
                if REPO.ready:
                    try:
                        qr_path = f"media/tickets/{code}.png"
                        REPO.write_bytes(qr_path, png, f"Билет {code}")
                        issued, _ = REPO.read_json("data/tickets.json")
                        rows = issued if isinstance(issued, list) else []
                        if not any(isinstance(row, dict) and row.get("code") == code for row in rows):
                            types = event.get("ticket_types") or []
                            rows.append({
                                "code": code,
                                "buyer": int(buyer_id),
                                "event_id": int(event_id),
                                "event_title": pick(event.get("title"), "ru"),
                                "starts_at": event.get("starts_at"),
                                "venue_name": event.get("venue_name"),
                                "address": event.get("address"),
                                "cover_url": event.get("cover_url"),
                                "type_title": pick((types[0] or {}).get("title"), "ru") if types else "",
                                "qty": int(qty or 1),
                                "status": "active",
                                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "qr_url": f"{WEBAPP_URL}/{qr_path}" if WEBAPP_URL else "",
                            })
                            REPO.write_json("data/tickets.json", rows, f"Билет {code}: покупка в чате")
                    except Exception as exc:
                        print(f"tickets file: {exc}", flush=True)
                caption = t(buyer_lang, "ticket_cap").format(event=title, qty=qty, code=code)
                sent = bot.send_photo(int(buyer_id), png, caption, ticket_keyboard(code, int(event_id), int(qty or 1)))
                if not sent.get("ok"):
                    bot.send(int(buyer_id), text)
            except Exception as exc:
                print(f"ticket image: {exc}", flush=True)
                bot.send(int(buyer_id), text)
        bot.send(chat_id, f"✅ {t(lang, 'confirmed')} → {buyer_id}")
        return

    if data.startswith("del:"):
        if not is_admin:
            bot.answer(call["id"], "—")
            return
        target = data.split(":", 1)[1]
        if target == "no":
            bot.answer(call["id"])
            bot.send(chat_id, t(lang, "del_cancel"))
            return
        if not REPO.ready:
            bot.answer(call["id"], "Нет доступа к репозиторию", alert=True)
            return
        try:
            stored, _ = REPO.read_json("data/events.json")
            updated, message_text = data_store.apply_op("event.delete", {"id": int(target)}, stored or [], [], {})
            REPO.write_json("data/events.json", updated["events"], f"Админка: удалено событие {target}")
        except Exception as exc:
            print(f"delete: {exc}", flush=True)
            bot.answer(call["id"], "Не получилось удалить", alert=True)
            return
        bot.answer(call["id"], "Удалено")
        bot.send(chat_id, f"🗑 {message_text}\n\nПриложение обновится через минуту.")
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
        bot.send(chat_id, t(lang, "help").format(brand=brand(lang)))
        return
    if text.startswith("/app"):
        if not WEBAPP_URL.startswith("https://"):
            bot.send(chat_id, "Приложение ещё не подключено.")
            return
        bot.send(chat_id, f"<b>{brand(lang)}</b>", app_button(lang))
        return
    if text.startswith("/channels"):
        if not CHANNELS:
            bot.send(chat_id, t(lang, "no_group"))
            return
        bot.send(chat_id, t(lang, "channels_title").format(brand=brand(lang)), channel_keyboard(lang))
        return
    if text.split()[0] in {"/events", "/del", "/hide", "/publish"}:
        handle_content_command(bot, message, text)
        return
    if text.startswith("/admin"):
        if user.get("id") not in (OWNERS | ADMINS):
            bot.send(chat_id, "Нет доступа к админке.")
            return
        url = f"{WEBAPP_URL}/?tab=admin" if WEBAPP_URL else ""
        if not url.startswith("https://"):
            bot.send(chat_id, "Приложение ещё не подключено.")
            return
        bot.send(chat_id, f"Админка «{brand(lang)}» 👇", {"inline_keyboard": [[{"text": "Открыть админку", "web_app": {"url": url}}]]})
        return
    if text.startswith("/check") or text.startswith("/in"):
        if user.get("id") not in (OWNERS | ADMINS | SCANNERS):
            bot.send(chat_id, t(lang, "checked_noaccess"))
            return
        redeem_now = text.startswith("/in")
        arg = text.split(maxsplit=1)[1] if len(text.split()) > 1 else ""
        bot.send(chat_id, scan_code(arg, user.get("id") or 0, lang, redeem=redeem_now))
        return

    # всё остальное — вопрос администратору
    if not text:
        return
    bot.send(chat_id, t(lang, "support_ok"))
    sender = f"{user.get('first_name', '')} @{user.get('username', '')} ({user.get('id')})"
    for admin in sorted(OWNERS | ADMINS):
        bot.send(admin, t(lang, "support").format(user=sender, text=text))


def format_when(value: str | None, lang: str) -> str:
    if not value:
        return ""
    try:
        from datetime import datetime

        moment = datetime.fromisoformat(value)
    except ValueError:
        return value[:16]
    months = {
        "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
        "uz": "yanvar fevral mart aprel may iyun iyul avgust sentabr oktabr noyabr dekabr".split(),
        "uz_cyrl": "январь феврал март апрель май июнь июль август сентябрь октябрь ноябрь декабрь".split(),
        "en": "January February March April May June July August September October November December".split(),
    }.get(lang) or []
    month = months[moment.month - 1] if months else str(moment.month)
    return f"{moment.day} {month} {moment.year} · {moment:%H:%M}"


def scan_code(raw: str, scanner_id: int, lang: str, *, redeem: bool) -> str:
    """Проверка кода билета. redeem=True гасит одно место, иначе просто показывает."""
    if not (raw or "").strip():
        return t(lang, "checked_usage")
    order_id, signature = tickets.split_code(raw)
    if not order_id:
        return t(lang, "checked_usage")
    # если подпись указана, она обязана сходиться, иначе это подделка
    if signature and ticket_code(order_id).upper() != f"{order_id.upper()}-{signature}":
        return t(lang, "checked_forged")
    if not REPO.ready:
        return t(lang, "checked_bad")
    try:
        orders, _ = private_repo().read_json("data/orders.json")
        orders = orders if isinstance(orders, list) else []
        if not redeem:
            found = tickets.peek(orders, order_id)
        else:
            found = tickets.redeem(orders, order_id, by=scanner_id)
            if found["status"] == "ok":
                private_repo().write_json("data/orders.json", orders, f"Вход: заказ {order_id}")
    except Exception as exc:
        print(f"scan: {exc}", flush=True)
        return "⚠️ Не удалось проверить, попробуйте ещё раз."
    if found["status"] == "not_found":
        return t(lang, "checked_bad")
    order = found["order"]
    fields = dict(
        id=order_id.upper(), event=order.get("event", ""), buyer=order.get("buyer", ""),
        qty=order.get("qty", 0), used=order.get("used", 0), left=found.get("left", 0), took=found.get("took", 0),
    )
    if found["status"] == "all_used":
        return t(lang, "checked_used").format(**fields)
    return t(lang, "checked_ok" if redeem else "checked_peek").format(**fields)


def message_lang(user: dict) -> str:
    code = (user.get("language_code") or "ru").lower()
    return "uz" if code.startswith("uz") else "en" if code.startswith("en") else "ru"


def handle_admin_data(bot: Bot, message: dict) -> None:
    """Кнопка «Сохранить» в админке Mini App: правка data/*.json через бота."""
    chat_id = message["chat"]["id"]
    user = message.get("from") or {}
    raw = (message.get("web_app_data") or {}).get("data") or ""

    # сканер открыт контролёрам: им можно только проверять билеты
    try:
        incoming = json.loads(raw)
    except Exception:
        incoming = None
    is_scan = isinstance(incoming, dict) and incoming.get("op") == "scan"
    if user.get("id") not in (OWNERS | ADMINS) and not (is_scan and user.get("id") in SCANNERS):
        bot.send(chat_id, t(message_lang(user), "checked_noaccess") if is_scan else "Нет доступа к админке.")
        return

    try:
        payload = json.loads(raw)
        if isinstance(payload, dict) and payload.get("op") == "scan":
            bot.send(chat_id, scan_code(str(payload.get("code", "")), user.get("id") or 0, message_lang(user), redeem=bool(payload.get("in", True))))
            return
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
            {"menu_button": {"type": "web_app", "text": "Золотая молодёжь", "web_app": {"url": WEBAPP_URL}}},
        )
    commands = {
        "ru": [
            {"command": "start", "description": "Открыть приложение"},
            {"command": "app", "description": "Билеты и события"},
            {"command": "channels", "description": "Наши каналы"},
            {"command": "group", "description": "Наша группа"},
            {"command": "help", "description": "Что умеет бот"},
        ],
        "uz": [
            {"command": "start", "description": "Ilovani ochish"},
            {"command": "app", "description": "Chiptalar va tadbirlar"},
            {"command": "channels", "description": "Kanallarimiz"},
            {"command": "group", "description": "Bizning guruh"},
            {"command": "help", "description": "Bot nimalar qiladi"},
        ],
        "en": [
            {"command": "start", "description": "Open the app"},
            {"command": "app", "description": "Tickets and events"},
            {"command": "channels", "description": "Our channels"},
            {"command": "group", "description": "Our group"},
            {"command": "help", "description": "What the bot can do"},
        ],
    }
    # команды по умолчанию: без них у клиента с другим языком список команд пустой
    bot.call("setMyCommands", {"commands": commands["ru"]})
    for lang, items in commands.items():
        bot.call("setMyCommands", {"commands": items, "language_code": lang})
    # на случай, если на боте остался старый webhook: иначе getUpdates получает 409
    bot.call("deleteWebhook", {"drop_pending_updates": False})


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
