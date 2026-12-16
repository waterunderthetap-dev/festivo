"""Превращение ORM-объектов в JSON для Mini App (с учётом языка)."""
from __future__ import annotations

from app.config import settings
from app.models import Event, Order, Ticket, TicketType, User
from app.utils import as_aware, effective_price, now_utc, pick


def ticket_type_out(tt: TicketType, lang: str) -> dict:
    price, is_early = effective_price(tt)
    return {
        "id": tt.id,
        "title": pick(tt.title, lang),
        "price": price,
        "price_regular": tt.price,
        "is_early": is_early,
        "early_until": as_aware(tt.early_until),
        "currency": tt.currency,
        "available": tt.available,
        "quantity": tt.quantity,
        "max_per_user": tt.max_per_user,
        "is_active": tt.is_active,
        "sale_start": as_aware(tt.sale_start),
        "sale_end": as_aware(tt.sale_end),
    }


def event_out(event: Event, lang: str, with_types: bool = True) -> dict:
    types = [t for t in (event.ticket_types or []) if t.is_active] if with_types else []
    prices = [
        effective_price(t)[0] for t in types if t.available > 0
    ] or [effective_price(t)[0] for t in types]
    return {
        "id": event.id,
        "server_time": now_utc(),
        "slug": event.slug,
        "title": pick(event.title, lang),
        "description": pick(event.description, lang),
        "program": pick(event.program, lang),
        "category": event.category,
        "venue_name": event.venue_name,
        "address": event.address,
        "lat": event.lat,
        "lng": event.lng,
        "starts_at": as_aware(event.starts_at),
        "ends_at": as_aware(event.ends_at),
        "status": event.status,
        "cover_url": event.cover_url,
        "gallery": event.gallery or [],
        "video_url": event.video_url,
        "currency": event.currency,
        "is_featured": event.is_featured,
        "min_price": min(prices) if prices else None,
        "available_total": sum(t.available for t in types),
        "ticket_types": [ticket_type_out(t, lang) for t in types],
        "title_i18n": event.title,
        "description_i18n": event.description,
        "program_i18n": event.program,
    }


def order_out(order: Order, lang: str) -> dict:
    return {
        "id": order.id,
        "status": order.status,
        "subtotal": order.subtotal,
        "discount": order.discount,
        "total": order.total,
        "currency": order.currency,
        "provider": order.provider,
        "promo_code": order.promo_code,
        "receipt_url": order.receipt_url,
        "expires_at": as_aware(order.expires_at),
        "created_at": as_aware(order.created_at),
        "paid_at": as_aware(order.paid_at),
        "event_id": order.event_id,
        "items": [
            {
                "ticket_type_id": item.ticket_type_id,
                "title": pick(item.title, lang),
                "qty": item.qty,
                "unit_price": item.unit_price,
                "total": item.unit_price * item.qty,
            }
            for item in order.items
        ],
        "tickets": [ticket_out(t, lang) for t in order.tickets],
    }


def ticket_out(ticket: Ticket, lang: str) -> dict:
    event = getattr(ticket, "event", None)
    return {
        "id": ticket.id,
        "token": ticket.token,
        "status": ticket.status,
        "event_id": ticket.event_id,
        "event_title": pick(event.title, lang) if event else "",
        "event_starts_at": as_aware(event.starts_at) if event else None,
        "venue_name": event.venue_name if event else None,
        "address": event.address if event else None,
        "cover_url": event.cover_url if event else None,
        "ticket_type": pick(getattr(ticket, "ticket_type", None).title if getattr(ticket, "ticket_type", None) else {}, lang),
        "qr_url": f"{settings.public_url.rstrip('/')}/api/tickets/qr/{ticket.token}.png",
        "used_at": as_aware(ticket.used_at),
    }


def me_out(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "language": user.language,
        "role": user.role,
        "is_admin": user.role in ("owner", "manager"),
        "is_staff": user.role in ("owner", "manager", "scanner"),
        "avatar": user.avatar_data,
    }


def venue_out(venue, lang: str, events_count: int = 0) -> dict:
    return {
        "id": venue.id,
        "name": venue.name,
        "city": venue.city,
        "address": venue.address,
        "lat": venue.lat,
        "lng": venue.lng,
        "cover_url": venue.cover_url,
        "description": pick(venue.description, lang),
        "is_pinned": venue.is_pinned,
        "events_count": events_count,
        "map_url": (
            f"https://maps.google.com/?q={venue.lat},{venue.lng}"
            if venue.lat is not None and venue.lng is not None
            else None
        ),
    }
