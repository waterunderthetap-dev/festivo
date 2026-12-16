import io

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_session
from app.deps import current_user
from app.models import Event, Ticket, TicketType, User
from app.serializers import ticket_out

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("/mine")
async def my_tickets(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    tickets = (
        await session.execute(
            select(Ticket)
            .where(Ticket.user_id == user.id)
            .options(selectinload(Ticket.event), selectinload(Ticket.ticket_type))
            .order_by(Ticket.id.desc())
            .limit(100)
        )
    ).scalars().all()
    return {"items": [ticket_out(t, user.language) for t in tickets]}


@router.get("/qr/{token}.png")
async def qr_png(token: str):
    """QR рисуется на сервере: в Mini App и в чате одна и та же картинка."""
    if len(token) > 400:
        raise HTTPException(status_code=400, detail="bad token")
    img = qrcode.make(token, box_size=10, border=2)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return Response(
        content=buffer.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
