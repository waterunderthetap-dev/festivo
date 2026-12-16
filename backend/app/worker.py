"""Воркер: истечение резервов, напоминания, очередь рассылок."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db import SessionLocal, init_models
from app.models import Broadcast, Event, Order, Reminder, Ticket, User
from app.services import notify
from app.services.orders import expire_orders
from app.utils import as_aware, now_utc, pick

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("worker")

TICK = 20  # секунд между циклами


async def tick_expire() -> None:
    async with SessionLocal() as session:
        count = await expire_orders(session)
        if count:
            log.info("expired orders: %s", count)


async def tick_reminders() -> None:
    """Напоминания за 24 и за 2 часа до начала события."""
    now = now_utc()
    windows = {"24h": (now + timedelta(hours=23), now + timedelta(hours=24)),
               "2h": (now + timedelta(hours=1), now + timedelta(hours=2))}

    async with SessionLocal() as session:
        for kind, (start, end) in windows.items():
            events = (
                await session.execute(
                    select(Event).where(Event.starts_at >= start, Event.starts_at <= end)
                )
            ).scalars().all()
            for event in events:
                orders = (
                    await session.execute(
                        select(Order).where(Order.event_id == event.id, Order.status == "paid")
                    )
                ).scalars().all()
                for order in orders:
                    exists = await session.scalar(
                        select(Reminder.id).where(
                            Reminder.order_id == order.id, Reminder.kind == kind
                        )
                    )
                    if exists:
                        continue
                    when = "через 24 часа" if kind == "24h" else "через 2 часа"
                    await notify.send_message(
                        order.user_id,
                        f"⏰ <b>{pick(event.title, 'ru')}</b> {when}\n"
                        f"{event.venue_name or ''} {as_aware(event.starts_at).strftime('%d.%m %H:%M')}",
                    )
                    session.add(Reminder(order_id=order.id, kind=kind))
                    await session.commit()
                    log.info("reminder %s -> order %s", kind, order.id)


async def tick_broadcast() -> None:
    async with SessionLocal() as session:
        broadcast = await session.scalar(
            select(Broadcast).where(Broadcast.status.in_(("queued", "running"))).order_by(Broadcast.id)
        )
        if not broadcast:
            return
        broadcast.status = "running"
        await session.commit()

        stmt = select(User.id).where(User.is_blocked.is_(False))
        if broadcast.segment == "buyers":
            stmt = stmt.where(User.id.in_(select(Order.user_id).where(Order.status == "paid")))
        elif broadcast.segment == "no_tickets":
            stmt = stmt.where(~User.id.in_(select(Ticket.user_id)))
        recipients = (await session.execute(stmt)).scalars().all()

        keyboard = None
        if broadcast.button_text and broadcast.button_url:
            keyboard = {"inline_keyboard": [[{"text": broadcast.button_text, "url": broadcast.button_url}]]}

        for user_id in recipients:
            try:
                if broadcast.photo_url:
                    result = await notify.send_photo(user_id, broadcast.photo_url, broadcast.text)
                else:
                    result = await notify.send_message(user_id, broadcast.text, keyboard)
                if result.get("ok"):
                    broadcast.sent += 1
                else:
                    broadcast.failed += 1
            except Exception:
                broadcast.failed += 1
            await asyncio.sleep(0.06)  # ~17 сообщений/сек: не ловим лимиты Telegram

        broadcast.status = "done"
        await session.commit()
        log.info("broadcast %s done: %s ok, %s failed", broadcast.id, broadcast.sent, broadcast.failed)


async def main() -> None:
    await init_models()
    log.info("worker started")
    while True:
        try:
            await tick_expire()
            await tick_reminders()
            await tick_broadcast()
        except Exception as exc:  # воркер не должен падать
            log.exception("tick failed: %s", exc)
        await asyncio.sleep(TICK)


if __name__ == "__main__":
    asyncio.run(main())
