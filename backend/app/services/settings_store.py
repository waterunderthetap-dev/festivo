"""Настройки бренда и текстов: меняются из админки без деплоя."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Setting

DEFAULT_SETTINGS: dict = {
    "brand_name": "Festivo",
    "accent_color": "#0A84FF",
    "logo_url": None,
    "support_contact": None,  # ник поддержки, если задан — показываем кнопкой
    "support_url": None,
    "payments_note": "Перевод на карту, затем загрузка чека.",
    "card_number": "8600 0000 0000 0000",
    "card_holder": "FESTIVO MCHJ",
    "enabled_providers": ["manual"],
    "terms_url": None,
    # --- соцсети и сообщество ---
    "instagram_url": None,
    "telegram_group_url": "https://t.me/zalatie",
    "telegram_channel_url": None,
    # Обязательная подписка перед кнопкой Mini App: [{"username": "festivo_news", "title": "Festivo news"}]
    # Группа/канал, на которые обязательна подписка. Бот должен быть админом.
    "required_channels": [
        {"username": "zalatie", "title": "Zalatie", "url": "https://t.me/zalatie"}
    ],
    "subscription_gate": True,
    # --- о создателе ---
    "creator": {
        "name": None,
        "role": None,
        "photo_url": None,
        "instagram_url": None,
        "telegram_url": None,
        "bio": {"uz": "", "uz_cyrl": "", "ru": "", "en": ""},
    },
    "about_text": {"uz": "", "uz_cyrl": "", "ru": "", "en": ""},
    "welcome_text": {
        "uz": "Festival va konsertlarga chiptalar bir joyda.",
        "uz_cyrl": "Фестивал ва концертларга чипталар бир жойда.",
        "ru": "Билеты на фестивали и концерты в одном месте.",
        "en": "Tickets to festivals and concerts in one place.",
    },
}


async def load_settings(session: AsyncSession) -> dict:
    rows = (await session.execute(select(Setting))).scalars().all()
    merged = dict(DEFAULT_SETTINGS)
    for row in rows:
        if isinstance(row.value, dict) and isinstance(merged.get(row.key), dict):
            merged[row.key] = {**merged[row.key], **row.value}
        else:
            merged[row.key] = row.value
    return merged


async def save_settings(session: AsyncSession, updates: dict) -> dict:
    for key, value in updates.items():
        if value is None:
            continue
        row = await session.get(Setting, key)
        if row:
            row.value = value
        else:
            session.add(Setting(key=key, value=value))
    await session.commit()
    return await load_settings(session)


async def get_value(session: AsyncSession, key: str, default=None):
    row = await session.get(Setting, key)
    if row is None:
        return DEFAULT_SETTINGS.get(key, default)
    return row.value
