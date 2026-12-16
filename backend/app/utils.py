"""Мелкие утилиты: переводы, деньги, даты, слаги."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

LANGS = ("uz", "uz_cyrl", "ru", "en")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def as_aware(value: datetime | None) -> datetime | None:
    """Приводит дату из БД к aware-UTC (sqlite отдаёт naive)."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def pick(translations: Any, lang: str = "ru", default: str = "") -> str:
    """Достаёт строку нужного языка с фолбэком: lang -> uz -> ru -> en -> первое значение."""
    if not translations:
        return default
    if isinstance(translations, str):
        return translations
    if not isinstance(translations, dict):
        return default
    for key in (lang, "uz", "ru", "en", "uz_cyrl"):
        value = translations.get(key)
        if value:
            return str(value)
    for value in translations.values():
        if value:
            return str(value)
    return default


def slugify(text: str) -> str:
    text = (text or "").strip().lower()
    table = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "j",
        "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
        "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts",
        "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu",
        "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
    }
    text = "".join(table.get(ch, ch) for ch in text)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "event"


def effective_price(ticket_type, moment: datetime | None = None) -> tuple[int, bool]:
    """Цена с учётом early bird. Возвращает (цена, действует_ли_ранняя_цена)."""
    moment = moment or now_utc()
    early = getattr(ticket_type, "early_price", None)
    until = getattr(ticket_type, "early_until", None)
    if early is not None and until is not None:
        until_aware = as_aware(until)
        if until_aware and moment < until_aware and early < ticket_type.price:
            return early, True
    return ticket_type.price, False


def fmt_money(amount: int, currency: str = "UZS") -> str:
    """1 250 000 UZS — с неразрывными пробелами, без копеек."""
    return f"{amount:,}".replace(",", " ") + f" {currency}"
