"""Зависимости FastAPI: текущий пользователь из initData, роли, админ-лог."""
from __future__ import annotations

import json

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.models import AdminLog, User
from app.security import validate_init_data
from app.utils import now_utc


def _user_payload(raw: str) -> dict:
    parsed = validate_init_data(raw)
    if not parsed or "user" not in parsed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid init data")
    return parsed["user"]


async def _upsert_user(session: AsyncSession, payload: dict, lang: str | None) -> User:
    tg_id = int(payload["id"])
    user = await session.get(User, tg_id)
    listed_role = settings.role_for(tg_id)
    is_listed_admin = listed_role != "user"
    if user is None:
        user = User(
            id=tg_id,
            username=payload.get("username"),
            first_name=payload.get("first_name"),
            last_name=payload.get("last_name"),
            language=(lang or payload.get("language_code") or settings.default_language),
            role=listed_role,
        )
        session.add(user)
    else:
        user.username = payload.get("username") or user.username
        user.first_name = payload.get("first_name") or user.first_name
        user.last_seen_at = now_utc()
        if is_listed_admin and user.role == "user":
            # Никогда не понижаем роль, выданную в админке, только повышаем
            user.role = listed_role
        if lang:
            user.language = lang
    await session.commit()
    await session.refresh(user)
    return user


async def current_user(
    x_init_data: str = Header(default="", alias="X-Init-Data"),
    x_lang: str | None = Header(default=None, alias="X-Lang"),
    x_dev_user: str | None = Header(default=None, alias="X-Dev-User"),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Каждый запрос проверяется по подписи initData — клиенту не доверяем."""
    if not x_init_data and settings.dev_mode and x_dev_user:
        # Локальный предпросмотр в браузере. В продакшене DEV_MODE выключен.
        payload = {
            "id": int(x_dev_user),
            "first_name": settings.dev_user_name,
            "username": settings.dev_user_handle,
        }
        user = await _upsert_user(session, payload, x_lang)
        return user
    payload = _user_payload(x_init_data)
    user = await _upsert_user(session, payload, x_lang)
    if user.is_blocked:
        raise HTTPException(status_code=403, detail="user blocked")
    return user


def require_roles(*roles: str):
    async def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="forbidden")
        return user

    return dependency


require_admin = require_roles("owner", "manager")
require_owner = require_roles("owner")
require_staff = require_roles("owner", "manager", "scanner")


async def log_admin(session: AsyncSession, user: User, action: str, payload: dict | None = None) -> None:
    session.add(AdminLog(user_id=user.id, action=action, payload=payload or {}))
    await session.commit()


def event_lang(user: User, header_lang: str | None) -> str:
    return header_lang if header_lang in ("uz", "uz_cyrl", "ru", "en") else user.language
