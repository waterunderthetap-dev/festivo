from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.deps import current_user
from app.models import SupportMessage, User
from app.schemas import SupportIn
from app.services import notify

router = APIRouter(prefix="/api/support", tags=["support"])


@router.post("")
async def send_to_support(
    payload: SupportIn,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    message = SupportMessage(user_id=user.id, text=payload.text)
    session.add(message)
    await session.commit()

    text = f"💬 <b>Поддержка</b> от @{user.username or user.id}:\n{payload.text}"
    for admin_id in settings.admin_id_list:
        await notify.send_message(admin_id, text)
    return {"ok": True, "id": message.id}


@router.get("")
async def history(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.execute(
            select(SupportMessage)
            .where(SupportMessage.user_id == user.id)
            .order_by(SupportMessage.id.asc())
            .limit(100)
        )
    ).scalars().all()
    return {
        "items": [
            {"id": m.id, "text": m.text, "from_admin": m.from_admin, "created_at": m.created_at}
            for m in rows
        ]
    }
