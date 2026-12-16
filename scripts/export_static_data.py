"""Выгружает события, локации и настройки в data/*.json для режима «только GitHub».

В режиме GitHub Pages нет сервера, поэтому приложение читает те же данные из
статических JSON. Скрипт нужен, чтобы не набивать файлы руками из базы.

    DATABASE_URL=... python -m scripts.export_static_data
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db import SessionLocal
from app.models import Event, Venue
from app.services.settings_store import load_settings
from app.utils import as_aware, effective_price

OUT = Path(__file__).resolve().parents[1] / "data"


def ticket_type_json(tt) -> dict:
    price, is_early = effective_price(tt)
    return {
        "id": tt.id,
        "title": tt.title or {},
        "price": price,
        "price_regular": tt.price,
        "is_early": is_early,
        "early_until": as_aware(tt.early_until).isoformat() if tt.early_until else None,
        "currency": tt.currency,
        "available": tt.available,
        "quantity": tt.quantity,
        "max_per_user": tt.max_per_user,
        "is_active": tt.is_active,
    }


def event_json(event) -> dict:
    return {
        "id": event.id,
        "slug": event.slug,
        "category": event.category,
        "title": event.title or {},
        "description": event.description or {},
        "program": event.program or {},
        "venue_name": event.venue_name,
        "address": event.address,
        "lat": event.lat,
        "lng": event.lng,
        "starts_at": as_aware(event.starts_at).isoformat(),
        "ends_at": as_aware(event.ends_at).isoformat() if event.ends_at else None,
        "status": event.status,
        "cover_url": event.cover_url,
        "gallery": event.gallery or [],
        "video_url": event.video_url,
        "currency": event.currency,
        "is_featured": event.is_featured,
        "ticket_types": [ticket_type_json(t) for t in (event.ticket_types or [])],
    }


def venue_json(venue) -> dict:
    return {
        "id": venue.id,
        "name": venue.name,
        "city": venue.city,
        "address": venue.address,
        "lat": venue.lat,
        "lng": venue.lng,
        "cover_url": venue.cover_url,
        "description": venue.description or {},
        "is_pinned": venue.is_pinned,
    }


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    async with SessionLocal() as session:
        events = (
            (await session.execute(select(Event).options(selectinload(Event.ticket_types))))
            .scalars()
            .unique()
            .all()
        )
        venues = (await session.execute(select(Venue))).scalars().all()
        cfg = await load_settings(session)

    public_settings = {
        key: cfg.get(key)
        for key in (
            "brand_name", "accent_color", "logo_url", "welcome_text", "instagram_url",
            "telegram_group_url", "telegram_channel_url", "support_contact", "creator",
            "about_text", "payments_note", "card_number", "card_holder", "terms_url",
        )
    }
    public_settings["mode"] = "github"

    (OUT / "events.json").write_text(
        json.dumps([event_json(e) for e in events], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT / "venues.json").write_text(
        json.dumps([venue_json(v) for v in venues], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT / "settings.json").write_text(
        json.dumps(public_settings, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"data/: {len(events)} событий, {len(venues)} локаций")


if __name__ == "__main__":
    asyncio.run(main())
