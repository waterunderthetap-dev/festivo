"""Публичный список локаций: карточки площадок с числом событий."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import current_user, event_lang
from app.models import Event, User, Venue
from app.serializers import venue_out

router = APIRouter(prefix="/api/venues", tags=["venues"])


@router.get("")
async def list_venues(
    user: User = Depends(current_user),
    x_lang: str | None = Header(default=None, alias="X-Lang"),
    session: AsyncSession = Depends(get_session),
):
    lang = event_lang(user, x_lang)
    venues = (
        await session.execute(
            select(Venue).order_by(Venue.is_pinned.desc(), Venue.sort_order.asc(), Venue.name.asc())
        )
    ).scalars().all()

    rows = await session.execute(
        select(func.lower(func.trim(Event.venue_name)), func.count(Event.id))
        .where(Event.status == "published", Event.venue_name.is_not(None))
        .group_by(func.lower(func.trim(Event.venue_name)))
    )
    counts = {str(name).strip().lower(): count for name, count in rows if name}

    return {
        "items": [
            venue_out(venue, lang, counts.get(venue.name.strip().lower(), 0))
            for venue in venues
        ]
    }
