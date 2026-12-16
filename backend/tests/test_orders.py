"""Резерв мест, оплата, идемпотентность, сканер, промокоды."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import Event, Order, OrderItem, Promo, Ticket, TicketType, User
from app.schemas import OrderIn, OrderItemIn
from app.services.orders import (
    OrderError,
    cancel_order,
    confirm_payment,
    create_order,
    expire_orders,
    refund_order,
    scan_ticket,
)
from app.utils import now_utc


async def seed(session, quantity: int = 10, price: int = 100000, max_per_user: int = 4):
    event = Event(
        slug=f"ev-{now_utc().timestamp()}",
        title={"ru": "Тест", "uz": "Test", "en": "Test", "uz_cyrl": "Тест"},
        description={},
        program={},
        starts_at=now_utc() + timedelta(days=10),
        status="published",
    )
    session.add(event)
    await session.flush()
    tt = TicketType(event_id=event.id, title={"ru": "Standard"}, price=price, quantity=quantity, max_per_user=max_per_user)
    session.add(tt)
    user = User(id=555, first_name="Buyer", language="ru")
    session.add(user)
    await session.commit()
    return event, tt, user


async def test_reserve_and_confirm(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)]))

    await session.refresh(tt)
    assert order.total == 200000
    assert tt.reserved == 2 and tt.sold == 0

    paid = await confirm_payment(session, order.id, "manual", None)
    await session.refresh(tt)
    assert paid.status == "paid"
    assert len(paid.tickets) == 2
    assert tt.sold == 2 and tt.reserved == 0
    assert all(t.status == "active" and t.token.count(".") == 1 for t in paid.tickets)


async def test_confirm_is_idempotent(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=1)]))

    await confirm_payment(session, order.id, "manual", None)
    await confirm_payment(session, order.id, "manual", None)
    await confirm_payment(session, order.id, "click", "12345")

    tickets = (await session.execute(select(func.count(Ticket.id)).where(Ticket.order_id == order.id))).scalar()
    await session.refresh(tt)
    assert tickets == 1
    assert tt.sold == 1


async def test_oversell_blocked(session):
    event, tt, user = await seed(session, quantity=3, max_per_user=10)
    with pytest.raises(OrderError) as exc:
        await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=4)]))
    assert exc.value.code == "sold_out"


async def test_per_user_limit(session):
    event, tt, user = await seed(session, quantity=20, max_per_user=2)
    await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)]))
    with pytest.raises(OrderError) as exc:
        await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=1)]))
    assert exc.value.code == "limit"


async def test_scan_once_only(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=1)]))
    paid = await confirm_payment(session, order.id, "manual", None)
    token = paid.tickets[0].token
    staff = User(id=999, role="scanner", first_name="Staff")

    first = await scan_ticket(session, token, staff)
    assert first["status"] == "ok"

    second = await scan_ticket(session, token, staff)
    assert second["status"] == "used"

    forged = await scan_ticket(session, "AAAA.BBBB", staff)
    assert forged["status"] == "invalid"


async def test_cancel_releases_seats(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=3)]))
    await session.refresh(tt)
    assert tt.reserved == 3

    await cancel_order(session, order.id)
    await session.refresh(tt)
    assert tt.reserved == 0
    assert (await session.get(Order, order.id)).status == "cancelled"


async def test_expire_releases_seats(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)]))
    order.expires_at = now_utc() - timedelta(minutes=1)
    await session.commit()

    released = await expire_orders(session)
    await session.refresh(tt)
    assert released >= 1
    assert tt.reserved == 0


async def test_promo_percent(session):
    event, tt, user = await seed(session, price=100000)
    session.add(Promo(code="FEST10", percent=10, is_active=True))
    await session.commit()

    order = await create_order(
        session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)], promo_code="fest10")
    )
    assert order.discount == 20000
    assert order.total == 180000


async def test_bad_promo(session):
    event, tt, user = await seed(session)
    with pytest.raises(OrderError):
        await create_order(
            session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=1)], promo_code="NOPE")
        )


async def test_refund_returns_seat(session):
    event, tt, user = await seed(session)
    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)]))
    paid = await confirm_payment(session, order.id, "manual", None)
    token = paid.tickets[0].token

    refunded = await refund_order(session, order.id)
    await session.refresh(tt)
    assert refunded.status == "refunded"
    assert tt.sold == 0

    staff = User(id=999, role="scanner")
    assert (await scan_ticket(session, token, staff))["status"] == "refunded"


async def test_early_bird_price(session):
    """До early_until действует ранняя цена, после — обычная."""
    from datetime import datetime, timezone

    event = Event(
        slug="early-bird",
        title={"ru": "Early"},
        description={},
        program={},
        starts_at=now_utc() + timedelta(days=30),
        status="published",
    )
    session.add(event)
    await session.flush()
    tt = TicketType(
        event_id=event.id,
        title={"ru": "Standard"},
        price=200000,
        early_price=120000,
        early_until=now_utc() + timedelta(days=2),
        quantity=100,
        max_per_user=5,
    )
    session.add(tt)
    user = User(id=606, first_name="Early", language="ru")
    session.add(user)
    await session.commit()

    order = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=2)]))
    assert order.total == 240000  # ранняя цена 120000 × 2

    # Сдвигаем окно в прошлое — цена становится обычной
    tt.early_until = datetime(2020, 1, 1, tzinfo=timezone.utc)
    await session.commit()
    order2 = await create_order(session, user, OrderIn(event_id=event.id, items=[OrderItemIn(ticket_type_id=tt.id, qty=1)]))
    assert order2.total == 200000


async def test_owner_and_manager_roles(session, make_init_data):
    from app.deps import _upsert_user

    owner = await _upsert_user(session, {"id": 1, "first_name": "Owner"}, "ru")
    manager = await _upsert_user(session, {"id": 2, "first_name": "Manager"}, "ru")
    plain = await _upsert_user(session, {"id": 3, "first_name": "User"}, "ru")
    assert owner.role == "owner"
    assert manager.role == "manager"
    assert plain.role == "user"
