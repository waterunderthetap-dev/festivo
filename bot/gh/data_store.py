"""Правка данных Festivo без сервера.

Админка в Mini App собирает изменение и отправляет его боту через web_app_data.
Здесь — чистая логика: применить операцию к спискам событий/локаций/настроек и
вернуть понятный ответ человеку. Файлы в репозиторий пишет github_api.py.
"""
from __future__ import annotations

from typing import Any

LANGS = ("ru", "uz", "uz_cyrl", "en")


class PatchError(Exception):
    """Операция не может быть применена: текст показывается админу."""


def _text(value: Any, limit: int = 300) -> str:
    return str(value or "").strip()[:limit]


def _dict(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {lang: _text(value.get(lang)) for lang in LANGS if _text(value.get(lang))}


def _keep(raw: dict, key: str, existing: Any, limit: int = 500) -> Any:
    """Поле не пришло из формы — оставляем как было (иначе сохранение затирает данные)."""
    if key not in raw:
        return existing
    value = raw.get(key)
    if value is None or value == "":
        return None
    return _text(value, limit)


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def next_id(items: list[dict]) -> int:
    return max([_int(item.get("id")) for item in items] + [0]) + 1


def _title(event: dict) -> str:
    titles = event.get("title") or {}
    return _text(titles.get("ru") or titles.get("uz") or titles.get("en") or "Без названия", 60)


def apply_event_save(events: list[dict], payload: dict) -> tuple[list[dict], str]:
    raw = payload.get("event")
    if not isinstance(raw, dict):
        raise PatchError("Пустое событие")

    title = _dict(raw.get("title"))
    if not title.get("ru") and not title.get("uz"):
        raise PatchError("Нужно название хотя бы на русском или узбекском")

    starts_at = _text(raw.get("starts_at"), 40)
    if not starts_at:
        raise PatchError("Нужна дата и время")

    status = _text(raw.get("status"), 12) or "published"
    if status not in ("draft", "published", "hidden"):
        status = "published"

    event_id = _int(raw.get("id"))
    existing = next((item for item in events if _int(item.get("id")) == event_id), None) if event_id else None

    ticket_types = raw.get("ticket_types")
    if not isinstance(ticket_types, list) or not ticket_types:
        ticket_types = (existing or {}).get("ticket_types") or []

    old_types = {_int(item.get("id")): item for item in ((existing or {}).get("ticket_types") or []) if isinstance(item, dict)}
    cleaned_types = []
    for index, item in enumerate(ticket_types):
        if not isinstance(item, dict):
            continue
        type_id = _int(item.get("id"), index + 1)
        # тип билета пришёл частично (например, только цена) — остальное берём из файла
        old = old_types.get(type_id, {})
        merged_type = {
            "id": type_id,
            "title": _dict(item.get("title")) or _dict(old.get("title")) or {"ru": "Standard"},
            "price": max(0, _int(item.get("price", old.get("price")))),
            "price_regular": max(0, _int(item.get("price_regular", old.get("price_regular")))) or None,
            "is_early": bool(item.get("is_early", old.get("is_early"))),
            "early_until": item.get("early_until", old.get("early_until")) or None,
            "currency": _text(item.get("currency") or old.get("currency"), 8) or "UZS",
            "available": max(0, _int(item.get("available", old.get("available")))),
            "quantity": max(0, _int(item.get("quantity", old.get("quantity")))),
            "max_per_user": max(1, _int(item.get("max_per_user", old.get("max_per_user")), 6)),
            "is_active": bool(item.get("is_active", old.get("is_active", True))),
        }
        cleaned_types.append(merged_type)
    if not cleaned_types:
        raise PatchError("Нужен хотя бы один тип билета")

    merged = dict(existing or {})
    merged.update(
        {
            "id": event_id or next_id(events),
            "slug": _keep(raw, "slug", (existing or {}).get("slug"), 60) or f"event-{event_id or next_id(events)}",
            "category": _text(raw.get("category"), 30) or "festival",
            "title": {**((existing or {}).get("title") or {}), **title},
            "description": {**((existing or {}).get("description") or {}), **_dict(raw.get("description"))},
            "program": {**((existing or {}).get("program") or {}), **_dict(raw.get("program"))},
            "venue_name": _keep(raw, "venue_name", (existing or {}).get("venue_name"), 120),
            "address": _keep(raw, "address", (existing or {}).get("address"), 160),
            "lat": raw["lat"] if "lat" in raw else (existing or {}).get("lat"),
            "lng": raw["lng"] if "lng" in raw else (existing or {}).get("lng"),
            "starts_at": starts_at,
            "ends_at": _keep(raw, "ends_at", (existing or {}).get("ends_at"), 40),
            "status": status,
            "cover_url": _keep(raw, "cover_url", (existing or {}).get("cover_url")),
            "gallery": raw.get("gallery") if isinstance(raw.get("gallery"), list) else (existing or {}).get("gallery") or [],
            "video_url": _keep(raw, "video_url", (existing or {}).get("video_url")),
            "currency": _keep(raw, "currency", (existing or {}).get("currency") or "UZS", 8),
            "is_featured": bool(raw.get("is_featured", (existing or {}).get("is_featured", False))),
            "ticket_types": cleaned_types,
        }
    )

    updated = [item for item in events if _int(item.get("id")) != merged["id"]]
    updated.append(merged)
    updated.sort(key=lambda item: (_text(item.get("starts_at")), _int(item.get("id"))))
    action = "обновлено" if existing else "добавлено"
    return updated, f"Событие {action}: {_title(merged)}"


def apply_event_delete(events: list[dict], payload: dict) -> tuple[list[dict], str]:
    event_id = _int(payload.get("id"))
    found = next((item for item in events if _int(item.get("id")) == event_id), None)
    if not found:
        raise PatchError("Событие не найдено")
    return [item for item in events if _int(item.get("id")) != event_id], f"Событие удалено: {_title(found)}"


def apply_event_status(events: list[dict], payload: dict) -> tuple[list[dict], str]:
    event_id = _int(payload.get("id"))
    status = _text(payload.get("status"), 12)
    if status not in ("draft", "published", "hidden"):
        raise PatchError("Неизвестный статус")
    found = next((item for item in events if _int(item.get("id")) == event_id), None)
    if not found:
        raise PatchError("Событие не найдено")
    found["status"] = status
    label = {"published": "опубликовано", "hidden": "скрыто", "draft": "в черновиках"}[status]
    return events, f"{_title(found)} — {label}"


def apply_venue_save(venues: list[dict], payload: dict) -> tuple[list[dict], str]:
    raw = payload.get("venue")
    if not isinstance(raw, dict):
        raise PatchError("Пустая локация")
    name = _text(raw.get("name"), 120)
    if not name:
        raise PatchError("Нужно название локации")

    venue_id = _int(raw.get("id"))
    existing = next((item for item in venues if _int(item.get("id")) == venue_id), None) if venue_id else None

    merged = dict(existing or {})
    merged.update(
        {
            "id": venue_id or next_id(venues),
            "name": name,
            "city": _keep(raw, "city", (existing or {}).get("city"), 60),
            "address": _keep(raw, "address", (existing or {}).get("address"), 160),
            "lat": raw["lat"] if "lat" in raw else (existing or {}).get("lat"),
            "lng": raw["lng"] if "lng" in raw else (existing or {}).get("lng"),
            "cover_url": _keep(raw, "cover_url", (existing or {}).get("cover_url")),
            "description": {**((existing or {}).get("description") or {}), **_dict(raw.get("description"))},
            "is_pinned": bool(raw.get("is_pinned", (existing or {}).get("is_pinned", False))),
        }
    )

    updated = [item for item in venues if _int(item.get("id")) != merged["id"]]
    updated.append(merged)
    updated.sort(key=lambda item: (not item.get("is_pinned"), _text(item.get("name"))))
    action = "обновлена" if existing else "добавлена"
    return updated, f"Локация {action}: {name}"


def apply_venue_delete(venues: list[dict], payload: dict) -> tuple[list[dict], str]:
    venue_id = _int(payload.get("id"))
    found = next((item for item in venues if _int(item.get("id")) == venue_id), None)
    if not found:
        raise PatchError("Локация не найдена")
    return [item for item in venues if _int(item.get("id")) != venue_id], f"Локация удалена: {_text(found.get('name'), 60)}"


SETTINGS_TEXT = (
    "brand_name",
    "instagram_url",
    "telegram_group_url",
    "telegram_channel_url",
    "support_contact",
    "payments_note",
    "card_number",
    "card_holder",
    "terms_url",
    "bot_username",
)


def apply_settings_save(settings: dict, payload: dict) -> tuple[dict, str]:
    raw = payload.get("settings")
    if not isinstance(raw, dict):
        raise PatchError("Пустые настройки")

    updated = dict(settings)
    changed: list[str] = []
    for key in SETTINGS_TEXT:
        if key in raw:
            updated[key] = _text(raw.get(key), 300) or None
            changed.append(key)
    for key in ("welcome_text", "about_text"):
        if key in raw:
            updated[key] = {**(settings.get(key) or {}), **_dict(raw.get(key))}
            changed.append(key)
    if "creator" in raw and isinstance(raw["creator"], dict):
        creator = {**(settings.get("creator") or {})}
        for key in ("name", "role", "photo_url", "instagram_url", "telegram_url"):
            if key in raw["creator"]:
                creator[key] = _text(raw["creator"].get(key), 300) or None
        if "bio" in raw["creator"]:
            creator["bio"] = {**(creator.get("bio") or {}), **_dict(raw["creator"]["bio"])}
        updated["creator"] = creator
        changed.append("creator")

    if not changed:
        raise PatchError("Нечего сохранять")
    return updated, "Настройки сохранены: " + ", ".join(sorted(set(changed)))


def apply_op(op: str, payload: dict, events: list[dict], venues: list[dict], settings: dict) -> dict:
    """Применить одну операцию админки. Возвращает изменённые коллекции и текст ответа."""
    events = list(events)
    venues = list(venues)
    settings = dict(settings)

    if op == "event.save":
        events, message = apply_event_save(events, payload)
    elif op == "event.delete":
        events, message = apply_event_delete(events, payload)
    elif op == "event.status":
        events, message = apply_event_status(events, payload)
    elif op == "venue.save":
        venues, message = apply_venue_save(venues, payload)
    elif op == "venue.delete":
        venues, message = apply_venue_delete(venues, payload)
    elif op == "settings.save":
        settings, message = apply_settings_save(settings, payload)
    else:
        raise PatchError(f"Неизвестная операция: {_text(op, 40)}")

    return {"events": events, "venues": venues, "settings": settings, "message": message}
