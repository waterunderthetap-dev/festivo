"""Заказы: резерв мест, оплата, выдача билетов, отмена, сканирование."""
from __future__ import annotations

import secrets
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import Order, OrderItem, Promo, Ticket, TicketType, User
from app.schemas import OrderIn
from app.security import issue_ticket_token, verify_ticket_token
from app.utils import as_aware, effective_price, now_utc


class OrderError(Exception):
    """Ожидаемая бизнес-ошибка: показывается пользователю как есть."""

    def __init__(self, message: str, code: str = "order_error"):
        super().__init__(message)
        self.message = message
        self.code = code


async def _load_types(session: AsyncSession, ids: list[int]) -> dict[int, TicketType]:
    """Блокируем строки типов билетов: защита от овербукинга при гонке."""
    result = await session.execute(
        select(TicketType).where(TicketType.id.in_(ids)).with_for_update()
    )
    return {tt.id: tt for tt in result.scalars().all()}


async def _user_open_qty(session: AsyncSession, user_id: int, ticket_type_id: int) -> int:
    """Сколько мест пользователь уже занял: купленные + зарезервированные."""
    paid = await session.scalar(
        select(func.coalesce(func.sum(OrderItem.qty), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.user_id == user_id,
            OrderItem.ticket_type_id == ticket_type_id,
            Order.status == "paid",
        )
    )
    open_orders = await session.scalar(
        select(func.coalesce(func.sum(OrderItem.qty), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.user_id == user_id,
            OrderItem.ticket_type_id == ticket_type_id,
            Order.status.in_(("created", "pending", "review")),
            Order.expires_at > now_utc(),
        )
    )
    return int(paid or 0) + int(open_orders or 0)


async def create_order(session: AsyncSession, user: User, payload: OrderIn) -> Order:
    ids = [item.ticket_type_id for item in payload.items]
    types = await _load_types(session, ids)
    if len(types) != len(set(ids)):
        raise OrderError("Некоторые билеты больше не доступны", "type_missing")

    moment = now_utc()
    subtotal = 0
    currency = settings.currency
    prepared: list[tuple[TicketType, int, int]] = []  # (тип, количество, цена за штуку)

    for item in payload.items:
        tt = types[item.ticket_type_id]
        if tt.event_id != payload.event_id or not tt.is_active:
            raise OrderError("Билет недоступен", "type_inactive")
        if tt.sale_start and as_aware(tt.sale_start) > moment:
            raise OrderError("Продажа ещё не началась", "sale_not_started")
        if tt.sale_end and as_aware(tt.sale_end) < moment:
            raise OrderError("Продажа завершена", "sale_ended")
        if tt.available < item.qty:
            raise OrderError(f"Осталось всего {tt.available} мест", "sold_out")

        already = await _user_open_qty(session, user.id, tt.id)
        if already + item.qty > tt.max_per_user:
            raise OrderError(
                f"Не больше {tt.max_per_user} билетов этого типа на человека", "limit"
            )

        unit_price, _ = effective_price(tt, moment)
        subtotal += unit_price * item.qty
        currency = tt.currency or currency
        prepared.append((tt, item.qty, unit_price))

    discount = 0
    promo = None
    if payload.promo_code:
        promo = await session.scalar(
            select(Promo).where(func.upper(Promo.code) == payload.promo_code.strip().upper())
        )
        if not promo or not promo.is_active:
            raise OrderError("Промокод не найден", "promo_invalid")
        if promo.event_id and promo.event_id != payload.event_id:
            raise OrderError("Промокод не подходит к этому событию", "promo_event")
        if promo.usage_limit and promo.used >= promo.usage_limit:
            raise OrderError("Промокод больше не действует", "promo_used")
        if promo.valid_until and as_aware(promo.valid_until) < moment:
            raise OrderError("Срок действия промокода истёк", "promo_expired")
        discount = subtotal * promo.percent // 100 if promo.percent else min(promo.amount, subtotal)

    order = Order(
        user_id=user.id,
        event_id=payload.event_id,
        status="created",
        subtotal=subtotal,
        discount=discount,
        total=max(0, subtotal - discount),
        currency=currency,
        promo_code=promo.code if promo else None,
        provider=payload.provider,
        expires_at=moment + timedelta(minutes=settings.order_ttl_minutes),
    )
    session.add(order)
    await session.flush()

    for tt, qty, unit_price in prepared:
        tt.reserved += qty  # резерв держим на счётчике под блокировкой строки
        session.add(
            OrderItem(
                order_id=order.id,
                ticket_type_id=tt.id,
                qty=qty,
                unit_price=unit_price,
                title=tt.title,
            )
        )

    await session.commit()
    return await get_order(session, order.id)


async def get_order(session: AsyncSession, order_id: int) -> Order:
    order = await session.scalar(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items), selectinload(Order.tickets))
        # populate_existing: иначе уже загруженные пустые связи не обновятся
        .execution_options(populate_existing=True)
    )
    if not order:
        raise OrderError("Заказ не найден", "order_missing")
    return order


async def mark_pending(session: AsyncSession, order: Order, provider: str, ref: str | None = None) -> Order:
    if order.status == "paid":
        return order
    order.provider = provider
    if ref:
        order.payment_ref = ref
    if order.status == "created":
        order.status = "pending"
    await session.commit()
    return order


async def mark_review(session: AsyncSession, order: Order, receipt_url: str) -> Order:
    if order.status == "paid":
        return order
    order.receipt_url = receipt_url
    order.status = "review"
    await session.commit()
    return order


async def confirm_payment(session: AsyncSession, order_id: int, provider: str, ref: str | None = None) -> Order:
    """Идемпотентно подтверждает оплату и выдаёт билеты. Повторный вызов не дублирует."""
    order = await session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if not order:
        raise OrderError("Заказ не найден", "order_missing")
    if order.status == "paid":
        return await get_order(session, order.id)

    items = (
        await session.execute(select(OrderItem).where(OrderItem.order_id == order.id))
    ).scalars().all()

    types = await _load_types(session, [item.ticket_type_id for item in items])
    for item in items:
        tt = types[item.ticket_type_id]
        tt.reserved = max(0, tt.reserved - item.qty)
        tt.sold += item.qty
        for _ in range(item.qty):
            ticket = Ticket(
                order_id=order.id,
                event_id=order.event_id,
                ticket_type_id=tt.id,
                user_id=order.user_id,
                token="pending",
                status="active",
            )
            session.add(ticket)
            await session.flush()
            ticket.token = issue_ticket_token(ticket.id, order.event_id, secrets.token_hex(4))

    if order.promo_code:
        promo = await session.scalar(select(Promo).where(Promo.code == order.promo_code).with_for_update())
        if promo:
            promo.used += 1

    order.status = "paid"
    order.provider = provider or order.provider
    order.payment_ref = ref or order.payment_ref
    order.paid_at = now_utc()
    await session.commit()
    return await get_order(session, order.id)


async def cancel_order(session: AsyncSession, order_id: int, status: str = "cancelled") -> None:
    order = await session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if not order or order.status == "paid":
        return
    items = (
        await session.execute(select(OrderItem).where(OrderItem.order_id == order.id))
    ).scalars().all()
    if items:
        types = await _load_types(session, [item.ticket_type_id for item in items])
        for item in items:
            tt = types[item.ticket_type_id]
            tt.reserved = max(0, tt.reserved - item.qty)
    order.status = status
    await session.commit()


async def expire_orders(session: AsyncSession) -> int:
    """Возвращает в продажу места из просроченных заказов."""
    result = await session.execute(
        select(Order.id).where(
            Order.status.in_(("created", "pending")),
            Order.expires_at.is_not(None),
            Order.expires_at < now_utc(),
        )
    )
    ids = [row[0] for row in result.all()]
    for order_id in ids:
        await cancel_order(session, order_id)
    return len(ids)


async def refund_order(session: AsyncSession, order_id: int) -> Order:
    order = await session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if not order:
        raise OrderError("Заказ не найден", "order_missing")
    if order.status != "paid":
        raise OrderError("Возврат возможен только для оплаченного заказа", "not_paid")

    tickets = (
        await session.execute(select(Ticket).where(Ticket.order_id == order.id))
    ).scalars().all()
    types = await _load_types(session, [t.ticket_type_id for t in tickets])
    for ticket in tickets:
        if ticket.status == "active":
            ticket.status = "refunded"
            types[ticket.ticket_type_id].sold = max(0, types[ticket.ticket_type_id].sold - 1)

    order.status = "refunded"
    await session.commit()
    return await get_order(session, order.id)


async def scan_ticket(session: AsyncSession, token: str, staff: User) -> dict:
    """Проверка билета на входе. Повторно погасить нельзя."""
    payload = verify_ticket_token(token)
    if not payload:
        return {"status": "invalid", "message": "Билет не распознан"}

    ticket = await session.scalar(
        select(Ticket).where(Ticket.id == payload["t"]).with_for_update()
    )
    if not ticket:
        return {"status": "not_found", "message": "Билет не найден"}
    if ticket.token != token:
        return {"status": "invalid", "message": "Подпись не совпадает"}

    order = await session.scalar(select(Order).where(Order.id == ticket.order_id))
    if order and order.status == "refunded":
        return {"status": "refunded", "message": "Билет возвращён", "ticket_id": ticket.id}
    if ticket.status == "used":
        return {
            "status": "used",
            "message": "Билет уже использован",
            "ticket_id": ticket.id,
            "used_at": as_aware(ticket.used_at),
        }
    if ticket.status == "refunded":
        return {"status": "refunded", "message": "Билет возвращён", "ticket_id": ticket.id}

    ticket.status = "used"
    ticket.used_at = now_utc()
    ticket.used_by = staff.id
    await session.commit()
    return {
        "status": "ok",
        "message": "Вход разрешён",
        "ticket_id": ticket.id,
        "event_id": ticket.event_id,
        "used_at": as_aware(ticket.used_at),
    }
