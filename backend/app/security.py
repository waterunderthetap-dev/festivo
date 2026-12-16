"""Безопасность: проверка Telegram initData и подписанные токены билетов."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import urllib.parse

from app.config import settings

MAX_INIT_DATA_AGE = 24 * 60 * 60  # сутки: Mini App может жить долго


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64d(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def validate_init_data(raw: str, max_age: int = MAX_INIT_DATA_AGE) -> dict | None:
    """Проверяет подпись initData по алгоритму Telegram WebApp.

    Возвращает распарсенные данные или None, если подпись/срок не сошлись.
    """
    if not raw or not settings.bot_token:
        return None
    try:
        pairs = urllib.parse.parse_qsl(raw, keep_blank_values=True, strict_parsing=False)
    except Exception:
        return None

    received_hash = None
    data: dict[str, str] = {}
    for key, value in pairs:
        if key == "hash":
            received_hash = value
        else:
            data[key] = value

    if not received_hash:
        return None

    check_string = "\n".join(f"{k}={data[k]}" for k in sorted(data))
    secret_key = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated, received_hash):
        return None

    try:
        auth_date = int(data.get("auth_date", "0"))
    except ValueError:
        return None
    if max_age and auth_date and (time.time() - auth_date) > max_age:
        return None

    result: dict = dict(data)
    if "user" in data:
        try:
            result["user"] = json.loads(data["user"])
        except json.JSONDecodeError:
            return None
    return result


def issue_ticket_token(ticket_id: int, event_id: int, nonce: str) -> str:
    """Подписанный токен для QR. Подделать без TICKET_SECRET нельзя."""
    payload = {"t": ticket_id, "e": event_id, "n": nonce, "iat": int(time.time())}
    body = _b64e(json.dumps(payload, separators=(",", ":")).encode())
    signature = hmac.new(settings.ticket_secret.encode(), body.encode(), hashlib.sha256).digest()[:16]
    return f"{body}.{_b64e(signature)}"


def verify_ticket_token(token: str) -> dict | None:
    token = (token or "").strip()
    if "." not in token:
        return None
    body, _, signature = token.rpartition(".")
    expected = hmac.new(settings.ticket_secret.encode(), body.encode(), hashlib.sha256).digest()[:16]
    try:
        provided = _b64d(signature)
    except Exception:
        return None
    if not hmac.compare_digest(expected, provided):
        return None
    try:
        return json.loads(_b64d(body))
    except Exception:
        return None


def verify_webhook_secret(provided: str | None) -> bool:
    return bool(provided) and hmac.compare_digest(provided, settings.webhook_secret)
