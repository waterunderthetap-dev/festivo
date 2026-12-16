from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import require_staff
from app.models import User
from app.schemas import ScanIn
from app.services.orders import scan_ticket

router = APIRouter(prefix="/api/scan", tags=["scan"])


@router.post("")
async def scan(
    payload: ScanIn,
    staff: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
):
    return await scan_ticket(session, payload.token, staff)
