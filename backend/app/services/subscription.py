"""Проверка обязательной подписки на каналы.

Бот должен быть администратором канала, иначе Telegram не отдаст статус.
Если проверить нельзя (бот не админ, канал закрыт), мы не блокируем вход:
лучше пропустить человека, чем запереть всех снаружи.
"""
from __future__ import annotations

import time

from app.services import notify

MEMBER_STATUSES = {"creator", "administrator", "member"}
LEFT_STATUSES = {"left", "kicked"}
CACHE_TTL = 45.0

_cache: dict[int, tuple[float, dict]] = {}


async def check_subscription(user_id: int, channels: list[dict], *, force: bool = False) -> dict:
    channels = [c for c in (channels or []) if str(c.get("username", "")).strip()]
    if not channels:
        return {"required": False, "all_joined": True, "unverified": False, "channels": []}

    now = time.time()
    cached = _cache.get(user_id)
    if cached and not force and now - cached[0] < CACHE_TTL:
        return cached[1]

    items: list[dict] = []
    all_joined = True
    unverified = False

    for channel in channels:
        username = str(channel.get("username", "")).strip().lstrip("@")
        title = channel.get("title") or f"@{username}"
        response = await notify._call("getChatMember", {"chat_id": f"@{username}", "user_id": user_id})
        status = ""
        if response.get("ok"):
            payload = response.get("result") or {}
            status = str(payload.get("status", ""))
            if status == "restricted":
                joined = bool(payload.get("is_member"))
            else:
                joined = status in MEMBER_STATUSES
        elif response.get("description", "").lower().find("user not found") >= 0:
            joined = False
        else:
            joined = None  # проверить не смогли
            unverified = True

        if joined is False:
            all_joined = False

        items.append(
            {
                "username": username,
                "title": title,
                "url": channel.get("url") or f"https://t.me/{username}",
                "joined": joined,
            }
        )

    result = {"required": True, "all_joined": all_joined, "unverified": unverified, "channels": items}
    _cache[user_id] = (now, result)
    return result
