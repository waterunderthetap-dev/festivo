"""Отправка сообщений в Telegram напрямую через Bot API (без aiogram)."""
from __future__ import annotations

import httpx

from app.config import settings

API = "https://api.telegram.org/bot{token}/{method}"


async def _call(method: str, payload: dict) -> dict:
    if not settings.bot_token:
        return {"ok": False, "description": "no token"}
    async with httpx.AsyncClient(timeout=20) as client:
        try:
            response = await client.post(API.format(token=settings.bot_token, method=method), json=payload)
            return response.json()
        except Exception as exc:  # сеть/таймаут: не роняем воркер
            return {"ok": False, "description": str(exc)}


async def send_message(chat_id: int, text: str, keyboard: dict | None = None) -> dict:
    payload: dict = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if keyboard:
        payload["reply_markup"] = keyboard
    return await _call("sendMessage", payload)


async def send_photo(chat_id: int, photo_url: str, caption: str = "") -> dict:
    return await _call("sendPhoto", {"chat_id": chat_id, "photo": photo_url, "caption": caption, "parse_mode": "HTML"})


async def send_document(chat_id: int, document_url: str, caption: str = "") -> dict:
    return await _call("sendDocument", {"chat_id": chat_id, "document": document_url, "caption": caption})
