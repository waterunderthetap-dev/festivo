"""Аватар пользователя из Telegram.

Mini App не получает фото профиля в initData, поэтому берём его через бота:
getUserProfilePhotos → getFile → скачивание. Файл отдаём как data-URI, чтобы
токен бота никогда не попадал в браузер.
"""
from __future__ import annotations

import base64
import time

import httpx

from app.config import settings
from app.services import notify

API_FILE = "https://api.telegram.org/file/bot{token}/{path}"
MAX_BYTES = 120_000
CACHE_SECONDS = 7 * 24 * 3600


async def fetch_avatar(user_id: int) -> str | None:
    """data-URI с фото профиля или None, если фото нет/не удалось."""
    if not settings.bot_token:
        return None

    photos = await notify._call("getUserProfilePhotos", {"user_id": user_id, "limit": 1, "offset": 0})
    if not photos.get("ok"):
        return None
    total = int(photos.get("result", {}).get("total_count") or 0)
    if not total:
        return None

    sizes = (photos["result"].get("photos") or [[]])[0]
    if not sizes:
        return None
    # самый крупный размер в пределах лимита (иначе первая картинка не влезет)
    fitting = [s for s in sizes if int(s.get("file_size") or 0) <= MAX_BYTES]
    best = fitting[-1] if fitting else sizes[0]

    info = await notify._call("getFile", {"file_id": best.get("file_id")})
    if not info.get("ok"):
        return None
    path = (info.get("result") or {}).get("file_path")
    if not path:
        return None

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(API_FILE.format(token=settings.bot_token, path=path))
        if response.status_code != 200 or not response.content:
            return None
        if len(response.content) > MAX_BYTES:
            return None
        mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
        return f"data:{mime};base64,{base64.b64encode(response.content).decode()}"
    except Exception:
        return None


def is_stale(avatar_at) -> bool:
    if not avatar_at:
        return True
    return (time.time() - avatar_at.timestamp()) > CACHE_SECONDS
