from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import current_user
from app.models import User
from app.payments import available_providers
from app.serializers import me_out
from app.services.avatar import fetch_avatar, is_stale
from app.services.settings_store import load_settings
from app.services.subscription import check_subscription
from app.services.settings_store import load_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/subscription")
async def refresh_subscription(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    """Принудительная перепроверка подписки (кнопка «Проверить»)."""
    cfg = await load_settings(session)
    return await check_subscription(user.id, cfg.get("required_channels") or [], force=True)


@router.post("/session")
async def create_session(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    """Mini App при старте: кто я + настройки бренда + доступные способы оплаты."""
    cfg = await load_settings(session)
    subscription = await check_subscription(
        user.id, cfg.get("required_channels") or []
    ) if cfg.get("subscription_gate", True) else {"required": False, "all_joined": True, "unverified": False, "channels": []}

    # фото профиля: «бот знает тебя» — аватар из Telegram, кэш 7 дней
    if is_stale(user.avatar_at):
        fresh = await fetch_avatar(user.id)
        if fresh:
            user.avatar_data = fresh
        user.avatar_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(user)

    return {
        "subscription": subscription,
        "me": me_out(user),
        "settings": await load_settings(session),
        "providers": available_providers(),
    }
