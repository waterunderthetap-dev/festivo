from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.deps import current_user, event_lang
from app.models import Event, User
from app.serializers import event_out
from app.utils import now_utc

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("")
async def list_events(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = None,
    featured: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    lang = event_lang(user, None)
    stmt = (
        select(Event)
        .where(Event.status == "published")
        .options(selectinload(Event.ticket_types))
        .order_by(Event.starts_at.asc())
        .limit(limit)
    )
    if category and category != "all":
        stmt = stmt.where(Event.category == category)
    if featured:
        stmt = stmt.where(Event.is_featured.is_(True))
    events = (await session.execute(stmt)).scalars().all()

    if q:
        needle = q.strip().lower()
        events = [
            e for e in events
            if needle in " ".join(str(v) for v in (e.title or {}).values()).lower()
            or needle in (e.venue_name or "").lower()
            or needle in (e.address or "").lower()
        ]

    return {"items": [event_out(e, lang) for e in events]}


@router.get("/{event_id}")
async def get_event(
    event_id: int,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    event = await session.scalar(
        select(Event).where(Event.id == event_id).options(selectinload(Event.ticket_types))
    )
    if not event or event.status != "published":
        raise HTTPException(status_code=404, detail="event not found")
    return event_out(event, user.language)


@router.get("/by-slug/{slug}")
async def get_event_by_slug(
    slug: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    event = await session.scalar(
        select(Event).where(Event.slug == slug).options(selectinload(Event.ticket_types))
    )
    if not event or event.status != "published":
        raise HTTPException(status_code=404, detail="event not found")
    return event_out(event, user.language)


@router.get("/meta/categories")
async def categories(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.execute(
            select(Event.category).where(Event.status == "published").distinct()
        )
    ).scalars().all()
    return {"items": sorted({c for c in rows if c})}


@router.get("/meta/health")
async def health_of_events():
    return {"now": now_utc()}
