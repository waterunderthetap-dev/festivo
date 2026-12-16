"""Telegram-бот (aiogram 3, webhook). Работает в отдельном контейнере рядом с API."""
from __future__ import annotations

import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    KeyboardButton,
    MenuButtonWebApp,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.models import Event, Order, SupportMessage, Ticket, User
from app.services.orders import cancel_order, confirm_payment
from app.services.settings_store import load_settings
from app.services.subscription import check_subscription
from app.utils import as_aware, fmt_money, pick

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("bot")

dp = Dispatcher()

BOT_USERNAME = ""
FLOOD: dict[int, list[float]] = {}  # антиспам: время последних сообщений по пользователю


def is_flooding(user_id: int, limit: int = 6, window: float = 10.0) -> bool:
    """Не больше 6 сообщений за 10 секунд с одного аккаунта."""
    now_ts = asyncio.get_event_loop().time()
    stamps = [t for t in FLOOD.get(user_id, []) if now_ts - t < window]
    stamps.append(now_ts)
    FLOOD[user_id] = stamps
    return len(stamps) > limit

TEXTS = {
    "uz": {
        "hello": "Salom, {name}!{handle} 👋\n\nSizni taniyman — shu chatda chiptalaringiz turadi. Festival va konsertni tanlang, to'lang va QR-chiptani oling.",
        "open": "Ilovani ochish",
        "community": "💬 Bizning guruh",
        "community_invite": "Bizning guruh — e'lonlar, savollar va yangiliklar shu yerda:",
        "no_group": "Guruh havolasi hali sozlanmagan.",
        "help": "/start — boshlash\n/myid — Telegram ID\n/group — bizning guruh\n\nSavolingizni yozing — administrator javob beradi.",
        "event": "Tez orada",
        "from": "Narxlar",
        "sub_required": "Ilovani ochishdan oldin kanalimizga obuna bo'ling 👇\n\nObuna bo'lgach «Tekshirish» tugmasini bosing.",
        "sub_check": "✅ Tekshirish",
        "sub_ok": "Rahmat! Obuna tasdiqlandi.\nIlovani ochish uchun ko'k tugmani bosing 👇",
        "sub_not_yet": "Obuna hali tasdiqlanmadi. Kanalga o'ting va qayta tekshiring.",
    },
    "uz_cyrl": {
        "hello": "Салом, {name}!{handle} 👋\n\nСизни танийман — чипталарингиз шу чатда туради. Фестивал ёки концертни танланг, тўланг ва QR-чиптани олинг.",
        "open": "Иловани очиш",
        "community": "💬 Бизнинг гуруҳ",
        "community_invite": "Бизнинг гуруҳ — эълонлар, саволлар ва янгиликлар шу ерда:",
        "no_group": "Гуруҳ ҳаволаси ҳали созланмаган.",
        "help": "/start — бошлаш\n/myid — Telegram ID\n/group — бизнинг гуруҳ\n\nСаволингизни ёзинг — администратор жавоб беради.",
        "event": "Тез орада",
        "from": "Нархлар",
        "sub_required": "Иловани очишдан олдин каналимизга обуна бўлинг 👇\n\nОбуна бўлгач «Текшириш» тугмасини босинг.",
        "sub_check": "✅ Текшириш",
        "sub_ok": "Раҳмат! Обуна тасдиқланди.\nИловани очиш учун кўк тугмани босинг 👇",
        "sub_not_yet": "Обуна ҳали тасдиқланмади. Каналга ўтинг ва қайта текширинг.",
    },
    "ru": {
        "hello": "Привет, {name}!{handle} 👋\n\nЯ тебя помню — билеты будут приходить прямо в этот чат. Выбери событие, оплати и получи билет с QR.",
        "open": "Открыть приложение",
        "community": "💬 Наша группа",
        "community_invite": "Наша группа: анонсы, вопросы и новости — там:",
        "no_group": "Ссылка на группу пока не настроена.",
        "help": "/start — начать\n/myid — ваш Telegram ID\n/group — наша группа\n\nНапишите вопрос — админ ответит прямо в этом чате.",
        "event": "Скоро",
        "from": "Цены",
        "sub_required": "Перед открытием приложения подпишись на наш канал 👇\n\nПосле подписки нажми «Проверить».",
        "sub_check": "✅ Проверить",
        "sub_ok": "Спасибо! Подписка подтверждена.\nНажми синюю кнопку, чтобы открыть приложение 👇",
        "sub_not_yet": "Подписка пока не подтверждена. Перейди в канал и проверь ещё раз.",
    },
    "en": {
        "hello": "Hi, {name}!{handle} 👋\n\nI remember you — your tickets will land in this chat. Pick an event, pay and get a QR ticket.",
        "open": "Open app",
        "community": "💬 Our group",
        "community_invite": "Our group: announcements, questions and news:",
        "no_group": "Group link is not set yet.",
        "help": "/start — start\n/myid — your Telegram ID\n/group — our group\n\nSend a question and an admin will reply here.",
        "event": "Upcoming",
        "from": "Prices",
        "sub_required": "Please subscribe to our channel before opening the app 👇\n\nTap “Check” after subscribing.",
        "sub_check": "✅ Check",
        "sub_ok": "Thanks! Subscription confirmed.\nTap the blue button to open the app 👇",
        "sub_not_yet": "Subscription is not confirmed yet. Open the channel and check again.",
    },
}


def t(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["uz"]).get(key, TEXTS["uz"][key])


def webapp_url(start: str | None = None) -> str:
    base = settings.public_url.rstrip("/") + "/"
    return f"{base}?event={start}" if start else base


def app_inline(lang: str, event_id: int | None = None) -> InlineKeyboardMarkup:
    """Синяя кнопка открытия Mini App: inline web_app рендерится синим."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t(lang, "open"), web_app=WebAppInfo(url=webapp_url(event_id)))]]
    )


def subscribe_inline(lang: str, channels: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"📣 {c.get('title') or c.get('username')}", url=c.get("url") or f"https://t.me/{c.get('username')}")]
        for c in channels
    ]
    rows.append([InlineKeyboardButton(text=t(lang, "sub_check"), callback_data="check_sub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def gate_state(user_id: int, force: bool = False) -> dict:
    """Обязательная подписка: настройки берём из админки, статус — у Telegram."""
    async with SessionLocal() as session:
        cfg = await load_settings(session)
    if not cfg.get("subscription_gate", True):
        return {"required": False, "all_joined": True, "channels": []}
    return await check_subscription(user_id, cfg.get("required_channels") or [], force=force)


def hello_text(lang: str, message: Message) -> str:
    """Приветствие по имени + @username: бот узнаёт человека, как друга."""
    from_user = message.from_user
    name = (from_user.first_name or "").strip() or "friend"
    handle = f" (@{from_user.username})" if from_user.username else ""
    return t(lang, "hello").format(name=name, handle=handle)


async def community_url() -> str | None:
    """Ссылка на группу сообщества из настроек админки."""
    async with SessionLocal() as session:
        cfg = await load_settings(session)
    return (cfg.get("telegram_group_url") or "").strip() or None


async def app_inline_with_community(lang: str) -> InlineKeyboardMarkup:
    """Синяя кнопка Mini App + кнопка группы сообщества под ней."""
    rows = [[InlineKeyboardButton(text=t(lang, "open"), web_app=WebAppInfo(url=webapp_url()))]]
    group = await community_url()
    if group:
        rows.append([InlineKeyboardButton(text=t(lang, "community"), url=group)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def main_keyboard(lang: str, event_id: int | None = None) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "open"), web_app=WebAppInfo(url=webapp_url(event_id)))]],
        resize_keyboard=True,
        is_persistent=True,
    )


async def upsert_user(message: Message) -> User:
    async with SessionLocal() as session:
        user = await session.get(User, message.from_user.id)
        lang = (message.from_user.language_code or "uz")[:2]
        if lang not in ("uz", "ru", "en"):
            lang = settings.default_language
        if user is None:
            user = User(
                id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name,
                language=lang,
                role=(
                    "owner" if message.from_user.id in settings.owner_id_list
                    else "manager" if message.from_user.id in settings.admin_id_list
                    else "user"
                ),
            )
            session.add(user)
        else:
            user.username = message.from_user.username or user.username
            user.first_name = message.from_user.first_name or user.first_name
            if message.from_user.id in settings.owner_id_list:
                user.role = "owner"
            elif message.from_user.id in settings.admin_id_list and user.role == "user":
                user.role = "manager"
        await session.commit()
        await session.refresh(user)
        return user


@dp.message(CommandStart(deep_link=True))
async def start_deep(message: Message, command: CommandObject) -> None:
    """t.me/bot?start=event_12 — сразу показываем событие."""
    user = await upsert_user(message)
    state = await gate_state(user.id)
    if state["required"] and not state["all_joined"]:
        await message.answer(
            t(user.language, "sub_required"),
            reply_markup=subscribe_inline(user.language, state["channels"]),
        )
        return
    payload = (command.args or "").strip()
    if payload.startswith("event_"):
        try:
            event_id = int(payload.split("_", 1)[1])
        except (IndexError, ValueError):
            event_id = None
        if event_id:
            async with SessionLocal() as session:
                event = await session.get(Event, event_id)
                if event and event.status == "published":
                    caption = (
                        f"🎪 <b>{pick(event.title, user.language)}</b>\n"
                        f"{as_aware(event.starts_at).strftime('%d.%m.%Y %H:%M')}\n"
                        f"{event.venue_name or ''} {event.address or ''}"
                    )
                    if event.cover_url:
                        await message.answer_photo(event.cover_url, caption=caption)
                    else:
                        await message.answer(caption)
                    await message.answer(
                        hello_text(user.language, message),
                        reply_markup=main_keyboard(user.language, event_id),
                    )
                    return
    await message.answer(
        hello_text(user.language, message),
        reply_markup=main_keyboard(user.language),
    )


@dp.message(CommandStart())
async def start(message: Message) -> None:
    user = await upsert_user(message)
    state = await gate_state(user.id)
    if state["required"] and not state["all_joined"]:
        await message.answer(
            t(user.language, "sub_required"),
            reply_markup=subscribe_inline(user.language, state["channels"]),
        )
        return
    await message.answer(
        hello_text(user.language, message),
        reply_markup=await app_inline_with_community(user.language),
    )


@dp.callback_query(F.data == "check_sub")
async def check_sub_callback(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        db_user = await session.get(User, call.from_user.id)
    lang = db_user.language if db_user else settings.default_language
    state = await gate_state(call.from_user.id, force=True)
    if not state["required"] or state["all_joined"]:
        await call.message.edit_text(t(lang, "sub_ok"), reply_markup=await app_inline_with_community(lang))
        await call.answer()
        return
    await call.answer(t(lang, "sub_not_yet"), show_alert=True)


@dp.message(Command("group"))
async def group_cmd(message: Message) -> None:
    """Ссылка на группу сообщества."""
    lang = message.from_user.language_code or settings.default_language
    group = await community_url()
    if not group:
        await message.answer(t(lang, "no_group"))
        return
    await message.answer(
        t(lang, "community_invite"),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, "community"), url=group)]]
        ),
    )


@dp.message(Command("help"))
async def help_cmd(message: Message) -> None:
    user = await upsert_user(message)
    await message.answer(t(user.language, "help"), reply_markup=app_inline(user.language))


@dp.message(Command("myid"))
async def my_id(message: Message) -> None:
    await message.answer(f"<code>{message.from_user.id}</code>")


# ------------------------------------------------------------------ админ
async def _admin_only(message: Message) -> bool:
    if message.from_user.id not in settings.admin_id_list:
        return False
    return True


@dp.message(Command("pay"))
async def pay_cmd(message: Message, command: CommandObject) -> None:
    if not await _admin_only(message):
        return
    if not (command.args or "").isdigit():
        await message.answer("Использование: /pay 123")
        return
    order_id = int(command.args)
    async with SessionLocal() as session:
        order = await confirm_payment(session, order_id, "manual", None)
        for ticket in order.tickets:
            event = await session.get(Event, ticket.event_id)
            qr = f"{settings.public_url.rstrip('/')}/api/tickets/qr/{ticket.token}.png"
            await message.answer_photo(
                qr,
                caption=f"🎫 <b>{pick(event.title, 'ru') if event else 'Билет'}</b>\n#{ticket.id}",
            )
    await message.answer(f"✅ Заказ #{order_id} подтверждён, билеты выданы.")


@dp.message(Command("cancel"))
async def cancel_cmd(message: Message, command: CommandObject) -> None:
    if not await _admin_only(message):
        return
    if not (command.args or "").isdigit():
        await message.answer("Использование: /cancel 123")
        return
    async with SessionLocal() as session:
        await cancel_order(session, int(command.args))
    await message.answer("Заказ отменён.")


@dp.message(Command("stats"))
async def stats_cmd(message: Message) -> None:
    if not await _admin_only(message):
        return
    async with SessionLocal() as session:
        revenue = await session.scalar(
            select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == "paid")
        )
        orders = await session.scalar(select(func.count(Order.id)).where(Order.status == "paid"))
        tickets = await session.scalar(
            select(func.count(Ticket.id)).where(Ticket.status.in_(("active", "used")))
        )
        review = await session.scalar(select(func.count(Order.id)).where(Order.status == "review"))
    await message.answer(
        f"📊 <b>Итоги</b>\n"
        f"Выручка: {fmt_money(int(revenue or 0))}\n"
        f"Оплаченных заказов: {orders}\n"
        f"Билетов: {tickets}\n"
        f"Ждут проверки чека: {review}"
    )


@dp.message(Command("answer"))
async def answer_cmd(message: Message, command: CommandObject) -> None:
    if not await _admin_only(message):
        return
    args = (command.args or "").split(maxsplit=1)
    if len(args) < 2 or not args[0].isdigit():
        await message.answer("Использование: /answer <user_id> текст")
        return
    user_id, text = int(args[0]), args[1]
    await message.bot.send_message(user_id, f"💬 <b>Поддержка</b>\n{text}")
    async with SessionLocal() as session:
        session.add(SupportMessage(user_id=user_id, text=text, from_admin=True, admin_id=message.from_user.id))
        await session.commit()
    await message.answer("Отправлено.")


# ------------------------------------------------------------------ поддержка
@dp.inline_query()
async def inline_events(query: InlineQuery) -> None:
    """Инлайн-режим: находим события и делимся ими в любом чате."""
    needle = (query.query or "").strip().lower()
    async with SessionLocal() as session:
        events = (
            await session.execute(
                select(Event).where(Event.status == "published").order_by(Event.starts_at).limit(30)
            )
        ).scalars().all()

    results: list[InlineQueryResultArticle] = []
    for event in events:
        title = pick(event.title, "ru")
        venue = event.venue_name or ""
        if needle and needle not in title.lower() and needle not in venue.lower():
            continue
        when = as_aware(event.starts_at).strftime("%d.%m.%Y %H:%M")
        results.append(
            InlineQueryResultArticle(
                id=str(event.id),
                title=title,
                description=f"{when} · {venue}",
                input_message_content=InputTextMessageContent(
                    message_text=f"🎪 <b>{title}</b>\n{when}\n{venue}",
                    parse_mode="HTML",
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="Открыть в приложении",
                                url=f"https://t.me/{BOT_USERNAME}?start=event_{event.id}",
                            )
                        ]
                    ]
                ),
            )
        )

    await query.answer(results[:20], cache_time=30, is_personal=True)


@dp.message(F.text)
async def support(message: Message) -> None:
    if is_flooding(message.from_user.id):
        return
    user = await upsert_user(message)
    async with SessionLocal() as session:
        session.add(SupportMessage(user_id=user.id, text=message.text[:2000]))
        await session.commit()

    for admin_id in settings.admin_id_list:
        try:
            await message.bot.send_message(
                admin_id,
                f"💬 <b>Вопрос</b> от @{message.from_user.username or message.from_user.id}\n"
                f"{message.text[:1500]}\n\nОтветить: <code>/answer {message.from_user.id} текст</code>",
            )
        except Exception:
            log.warning("cannot notify admin %s", admin_id)

    await message.answer("✅ Принял вопрос, админ ответит здесь же.", reply_markup=main_keyboard(user.language))


async def on_startup(bot: Bot) -> None:
    global BOT_USERNAME
    me = await bot.get_me()
    BOT_USERNAME = me.username or ""
    url = settings.public_url.rstrip("/") + settings.webhook_path
    await bot.set_webhook(
        url,
        secret_token=settings.webhook_secret,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=False,
    )
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text=t(settings.default_language, "open"),
            web_app=WebAppInfo(url=webapp_url()),
        )
    )
    log.info("webhook set: %s", url)


def main() -> None:
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    app = web.Application()
    handler = SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=settings.webhook_secret)
    handler.register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)
    dp.startup.register(on_startup)
    web.run_app(app, host="0.0.0.0", port=8081)


if __name__ == "__main__":
    main()
