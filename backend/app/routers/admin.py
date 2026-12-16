"""Админ-API. Доступ только по роли из БД (владелец/менеджер/сканер)."""
from __future__ import annotations

import csv
import io
from datetime import timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.db import get_session
from app.deps import log_admin, require_admin, require_owner, require_staff
from app.models import (
    Venue,
    Broadcast,
    Event,
    Order,
    OrderItem,
    Promo,
    Ticket,
    TicketType,
    User,
)
from app.schemas import (
    VenueIn,
    BroadcastIn,
    ConfirmIn,
    EventIn,
    EventStatusIn,
    PromoIn,
    RoleIn,
    SettingsIn,
)
from app.serializers import event_out, order_out
from app.services import notify
from app.services.media import save_upload
from app.services.orders import confirm_payment, refund_order
from app.services.settings_store import load_settings, save_settings
from app.utils import now_utc, pick, slugify

router = APIRouter(prefix="/api/admin", tags=["admin"])


# ---------------------------------------------------------------- дашборд
@router.get("/stats")
async def stats(
    days: int = Query(default=30, ge=1, le=365),
    admin: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
):
    since = now_utc() - timedelta(days=days)
    paid_orders = (
        await session.execute(
            select(Order).where(Order.status == "paid", Order.paid_at >= since)
        )
    ).scalars().all()

    revenue = sum(o.total for o in paid_orders)
    tickets_sold = await session.scalar(
        select(func.count(Ticket.id)).where(Ticket.status.in_(("active", "used")))
    )
    today_start = now_utc().replace(hour=0, minute=0, second=0, microsecond=0)
    today_revenue = sum(o.total for o in paid_orders if o.paid_at and o.paid_at >= today_start)

    by_day: dict[str, int] = {}
    for order in paid_orders:
        if order.paid_at:
            key = order.paid_at.strftime("%Y-%m-%d")
            by_day[key] = by_day.get(key, 0) + order.total

    top = (
        await session.execute(
            select(Event.id, Event.title, func.coalesce(func.sum(Order.total), 0))
            .join(Order, Order.event_id == Event.id)
            .where(Order.status == "paid", Order.paid_at >= since)
            .group_by(Event.id, Event.title)
            .order_by(func.sum(Order.total).desc())
            .limit(5)
        )
    ).all()

    pending_review = await session.scalar(
        select(func.count(Order.id)).where(Order.status == "review")
    )

    return {
        "revenue": revenue,
        "revenue_today": today_revenue,
        "orders": len(paid_orders),
        "tickets_sold": int(tickets_sold or 0),
        "pending_review": int(pending_review or 0),
        "by_day": [{"date": k, "value": v} for k, v in sorted(by_day.items())],
        "top_events": [
            {"id": row[0], "title": pick(row[1], admin.language), "revenue": int(row[2])}
            for row in top
        ],
    }


# ---------------------------------------------------------------- события
@router.get("/events")
async def admin_events(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    events = (
        await session.execute(
            select(Event).options(selectinload(Event.ticket_types)).order_by(Event.starts_at.desc())
        )
    ).scalars().all()
    return {"items": [event_out(e, admin.language) for e in events]}


def _apply_event(event: Event, payload: EventIn) -> None:
    event.title = payload.title.model_dump()
    event.description = payload.description.model_dump()
    event.program = payload.program.model_dump()
    event.category = payload.category
    event.venue_name = payload.venue_name
    event.address = payload.address
    event.lat = payload.lat
    event.lng = payload.lng
    event.starts_at = payload.starts_at
    event.ends_at = payload.ends_at
    event.status = payload.status
    event.cover_url = payload.cover_url
    event.gallery = payload.gallery
    event.video_url = payload.video_url
    event.currency = payload.currency
    event.is_featured = payload.is_featured
    event.sort_order = payload.sort_order


@router.post("/events")
async def create_event(
    payload: EventIn,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    base_slug = payload.slug or slugify(payload.title.ru or payload.title.uz or "event")
    slug = base_slug
    counter = 2
    while await session.scalar(select(Event.id).where(Event.slug == slug)):
        slug = f"{base_slug}-{counter}"
        counter += 1

    event = Event(slug=slug, starts_at=payload.starts_at, title=payload.title.model_dump())
    _apply_event(event, payload)
    event.slug = slug
    session.add(event)
    await session.flush()

    for index, tt in enumerate(payload.ticket_types or []):
        session.add(
            TicketType(
                event_id=event.id,
                title=tt.title.model_dump(),
                price=tt.price,
                early_price=tt.early_price,
                early_until=tt.early_until,
                currency=tt.currency,
                quantity=tt.quantity,
                max_per_user=tt.max_per_user,
                sale_start=tt.sale_start,
                sale_end=tt.sale_end,
                is_active=tt.is_active,
                sort_order=tt.sort_order or index,
            )
        )

    await session.commit()
    await log_admin(session, admin, "event.create", {"id": event.id, "slug": slug})
    return {"id": event.id, "slug": slug}


@router.put("/events/{event_id}")
async def update_event(
    event_id: int,
    payload: EventIn,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    event = await session.scalar(
        select(Event).where(Event.id == event_id).options(selectinload(Event.ticket_types))
    )
    if not event:
        raise HTTPException(status_code=404, detail="event not found")

    _apply_event(event, payload)
    if payload.slug:
        event.slug = payload.slug

    if payload.ticket_types is not None:
        existing = {tt.id: tt for tt in event.ticket_types}
        keep_ids: set[int] = set()
        for index, tt in enumerate(payload.ticket_types):
            if tt.id and tt.id in existing:
                row = existing[tt.id]
                row.title = tt.title.model_dump()
                row.price = tt.price
                row.early_price = tt.early_price
                row.early_until = tt.early_until
                row.currency = tt.currency
                row.quantity = tt.quantity
                row.max_per_user = tt.max_per_user
                row.sale_start = tt.sale_start
                row.sale_end = tt.sale_end
                row.is_active = tt.is_active
                row.sort_order = tt.sort_order or index
                keep_ids.add(tt.id)
            else:
                session.add(
                    TicketType(
                        event_id=event.id,
                        title=tt.title.model_dump(),
                        price=tt.price,
                        early_price=tt.early_price,
                        early_until=tt.early_until,
                        currency=tt.currency,
                        quantity=tt.quantity,
                        max_per_user=tt.max_per_user,
                        sale_start=tt.sale_start,
                        sale_end=tt.sale_end,
                        is_active=tt.is_active,
                        sort_order=tt.sort_order or index,
                    )
                )
        # Удаляем только типы без продаж, иначе ломаем историю заказов
        for tt in event.ticket_types:
            if tt.id not in keep_ids and tt.sold == 0 and tt.reserved == 0:
                await session.delete(tt)

    await session.commit()
    await log_admin(session, admin, "event.update", {"id": event.id})
    return {"ok": True}


@router.patch("/events/{event_id}/status")
async def set_event_status(
    event_id: int,
    payload: EventStatusIn,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    event = await session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="event not found")
    event.status = payload.status
    await session.commit()
    await log_admin(session, admin, "event.status", {"id": event_id, "status": payload.status})
    return {"ok": True}


@router.delete("/events/{event_id}")
async def delete_event(
    event_id: int,
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    event = await session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="event not found")
    sold = await session.scalar(
        select(func.count(Ticket.id)).where(Ticket.event_id == event_id, Ticket.status == "active")
    )
    if sold:
        raise HTTPException(status_code=409, detail="Есть активные билеты: скройте событие вместо удаления")
    await session.delete(event)
    await session.commit()
    await log_admin(session, admin, "event.delete", {"id": event_id})
    return {"ok": True}


@router.post("/events/{event_id}/duplicate")
async def duplicate_event(
    event_id: int,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    event = await session.scalar(
        select(Event).where(Event.id == event_id).options(selectinload(Event.ticket_types))
    )
    if not event:
        raise HTTPException(status_code=404, detail="event not found")
    copy = Event(
        slug=f"{event.slug}-copy-{int(now_utc().timestamp())}",
        title=dict(event.title),
        description=dict(event.description),
        program=dict(event.program),
        category=event.category,
        venue_name=event.venue_name,
        address=event.address,
        lat=event.lat,
        lng=event.lng,
        starts_at=event.starts_at,
        ends_at=event.ends_at,
        status="draft",
        cover_url=event.cover_url,
        gallery=list(event.gallery or []),
        video_url=event.video_url,
        currency=event.currency,
        is_featured=False,
        sort_order=event.sort_order,
    )
    session.add(copy)
    await session.flush()
    for tt in event.ticket_types:
        session.add(
            TicketType(
                event_id=copy.id,
                title=dict(tt.title),
                price=tt.price,
                early_price=tt.early_price,
                early_until=tt.early_until,
                currency=tt.currency,
                quantity=tt.quantity,
                max_per_user=tt.max_per_user,
                sale_start=tt.sale_start,
                sale_end=tt.sale_end,
                is_active=tt.is_active,
                sort_order=tt.sort_order,
            )
        )
    await session.commit()
    await log_admin(session, admin, "event.duplicate", {"from": event_id, "to": copy.id})
    return {"id": copy.id, "slug": copy.slug}


# ---------------------------------------------------------------- заказы
@router.get("/orders")
async def admin_orders(
    status: str | None = None,
    q: str | None = None,
    limit: int = Query(default=100, ge=1, le=300),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.tickets))
        .order_by(Order.id.desc())
        .limit(limit)
    )
    if status and status != "all":
        stmt = stmt.where(Order.status == status)
    if q:
        if q.isdigit():
            stmt = stmt.where(or_(Order.id == int(q), Order.user_id == int(q)))
        else:
            stmt = stmt.where(Order.payment_ref.ilike(f"%{q}%"))
    orders = (await session.execute(stmt)).scalars().all()
    return {"items": [order_out(o, admin.language) for o in orders]}


@router.post("/orders/{order_id}/confirm")
async def confirm_order(
    order_id: int,
    payload: ConfirmIn | None = None,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    order = await confirm_payment(session, order_id, "manual", None)
    await log_admin(session, admin, "order.confirm", {"id": order_id})
    await _send_tickets(order, session)
    return {"ok": True, "order": order_out(order, admin.language)}


@router.post("/orders/{order_id}/refund")
async def refund(
    order_id: int,
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    order = await refund_order(session, order_id)
    await log_admin(session, admin, "order.refund", {"id": order_id})
    await notify.send_message(order.user_id, f"↩️ Возврат по заказу #{order.id} оформлен.")
    return {"ok": True, "order": order_out(order, admin.language)}


async def _send_tickets(order: Order, session: AsyncSession) -> None:
    """Отправляет билеты в чат: картинка с QR + подпись."""
    for ticket in order.tickets:
        event = await session.get(Event, ticket.event_id)
        qr_url = f"{settings.public_url.rstrip('/')}/api/tickets/qr/{ticket.token}.png"
        caption = (
            f"🎫 <b>{pick(event.title, 'ru') if event else 'Билет'}</b>\n"
            f"{event.venue_name if event else ''}\n"
            f"Покажите этот QR на входе."
        )
        await notify.send_photo(ticket.user_id, qr_url, caption)


# ---------------------------------------------------------------- промокоды
@router.get("/promos")
async def list_promos(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    rows = (await session.execute(select(Promo).order_by(Promo.id.desc()))).scalars().all()
    return {
        "items": [
            {
                "id": p.id,
                "code": p.code,
                "event_id": p.event_id,
                "percent": p.percent,
                "amount": p.amount,
                "usage_limit": p.usage_limit,
                "used": p.used,
                "is_active": p.is_active,
                "valid_until": p.valid_until,
            }
            for p in rows
        ]
    }


@router.post("/promos")
async def upsert_promo(
    payload: PromoIn,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    code = payload.code.strip().upper()
    promo = await session.scalar(select(Promo).where(Promo.code == code))
    if promo is None:
        promo = Promo(code=code)
        session.add(promo)
    promo.event_id = payload.event_id
    promo.percent = payload.percent
    promo.amount = payload.amount
    promo.usage_limit = payload.usage_limit
    promo.valid_until = payload.valid_until
    promo.is_active = payload.is_active
    await session.commit()
    await log_admin(session, admin, "promo.upsert", {"code": code})
    return {"ok": True, "id": promo.id}


# ---------------------------------------------------------------- пользователи
@router.get("/users")
async def list_users(
    q: str | None = None,
    limit: int = Query(default=100, ge=1, le=300),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    stmt = select(User).order_by(User.created_at.desc()).limit(limit)
    if q:
        if q.isdigit():
            stmt = stmt.where(User.id == int(q))
        else:
            stmt = stmt.where(User.username.ilike(f"%{q}%"))
    rows = (await session.execute(stmt)).scalars().all()
    return {
        "items": [
            {
                "id": u.id,
                "username": u.username,
                "first_name": u.first_name,
                "role": u.role,
                "is_blocked": u.is_blocked,
                "language": u.language,
                "created_at": u.created_at,
            }
            for u in rows
        ]
    }


@router.post("/users/{user_id}/role")
async def set_role(
    user_id: int,
    payload: RoleIn,
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    user.role = payload.role
    await session.commit()
    await log_admin(session, admin, "user.role", {"id": user_id, "role": payload.role})
    return {"ok": True}


@router.post("/users/{user_id}/block")
async def block_user(
    user_id: int,
    blocked: bool = True,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    user.is_blocked = blocked
    await session.commit()
    await log_admin(session, admin, "user.block", {"id": user_id, "blocked": blocked})
    return {"ok": True}


# ---------------------------------------------------------------- медиа
@router.post("/media")
async def upload_media(
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
):
    saved = await save_upload(file)
    return saved


# ---------------------------------------------------------------- настройки
@router.get("/venues")
async def admin_venues(
    user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    rows = (await session.execute(select(Venue).order_by(Venue.is_pinned.desc(), Venue.sort_order))).scalars().all()
    return {
        "items": [
            {
                "id": v.id,
                "name": v.name,
                "city": v.city,
                "address": v.address,
                "lat": v.lat,
                "lng": v.lng,
                "cover_url": v.cover_url,
                "description": v.description,
                "is_pinned": v.is_pinned,
                "sort_order": v.sort_order,
            }
            for v in rows
        ]
    }


@router.post("/venues")
async def create_venue(
    payload: VenueIn,
    user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    venue = Venue(
        name=payload.name,
        city=payload.city,
        address=payload.address,
        lat=payload.lat,
        lng=payload.lng,
        cover_url=payload.cover_url,
        description=payload.description.model_dump(),
        is_pinned=payload.is_pinned,
        sort_order=payload.sort_order,
    )
    session.add(venue)
    await session.commit()
    await session.refresh(venue)
    await log_action(session, user, "venue.create", {"id": venue.id, "name": venue.name})
    return {"id": venue.id}


@router.put("/venues/{venue_id}")
async def update_venue(
    venue_id: int,
    payload: VenueIn,
    user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    venue = await session.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Локация не найдена")
    for field in ("name", "city", "address", "lat", "lng", "cover_url", "is_pinned", "sort_order"):
        setattr(venue, field, getattr(payload, field))
    venue.description = payload.description.model_dump()
    await session.commit()
    await log_action(session, user, "venue.update", {"id": venue_id})
    return {"ok": True}


@router.delete("/venues/{venue_id}")
async def delete_venue(
    venue_id: int,
    user: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    venue = await session.get(Venue, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Локация не найдена")
    await session.delete(venue)
    await session.commit()
    await log_action(session, user, "venue.delete", {"id": venue_id})
    return {"ok": True}


@router.get("/settings")
async def get_settings(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    return await load_settings(session)


@router.put("/settings")
async def put_settings(
    payload: SettingsIn,
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if "welcome_text" in updates and isinstance(updates["welcome_text"], dict):
        updates["welcome_text"] = {k: v for k, v in updates["welcome_text"].items() if v}
    result = await save_settings(session, updates)
    await log_admin(session, admin, "settings.update", {"keys": list(updates)})
    return result


# ---------------------------------------------------------------- рассылки
@router.post("/broadcast")
async def broadcast(
    payload: BroadcastIn,
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    row = Broadcast(
        text=payload.text,
        photo_url=payload.photo_url,
        button_text=payload.button_text,
        button_url=payload.button_url,
        segment=payload.segment,
        status="queued",
    )
    session.add(row)
    await session.commit()
    await log_admin(session, admin, "broadcast.queue", {"id": row.id, "segment": payload.segment})
    return {"ok": True, "id": row.id}


@router.get("/broadcast")
async def broadcast_list(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.execute(select(Broadcast).order_by(Broadcast.id.desc()).limit(20))
    ).scalars().all()
    return {
        "items": [
            {
                "id": b.id,
                "text": b.text[:120],
                "segment": b.segment,
                "status": b.status,
                "sent": b.sent,
                "failed": b.failed,
                "created_at": b.created_at,
            }
            for b in rows
        ]
    }


# ---------------------------------------------------------------- журнал и экспорт
@router.get("/logs")
async def logs(
    limit: int = Query(default=100, ge=1, le=500),
    admin: User = Depends(require_owner),
    session: AsyncSession = Depends(get_session),
):
    from app.models import AdminLog

    rows = (
        await session.execute(select(AdminLog).order_by(AdminLog.id.desc()).limit(limit))
    ).scalars().all()
    return {
        "items": [
            {"id": r.id, "user_id": r.user_id, "action": r.action, "payload": r.payload, "created_at": r.created_at}
            for r in rows
        ]
    }


@router.get("/export.csv")
async def export_csv(
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.execute(
            select(Order).options(selectinload(Order.items)).order_by(Order.id.desc()).limit(5000)
        )
    ).scalars().all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["order_id", "created_at", "paid_at", "status", "user_id", "event_id", "total", "currency", "provider", "items"])
    for order in rows:
        items = "; ".join(f"{pick(i.title, 'ru')} x{i.qty}" for i in order.items)
        writer.writerow([
            order.id,
            order.created_at,
            order.paid_at,
            order.status,
            order.user_id,
            order.event_id,
            order.total,
            order.currency,
            order.provider,
            items,
        ])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=orders.csv"},
    )
