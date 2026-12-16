"""Click (my.click.uz): ссылка на оплату + проверка webhook'ов по md5-подписи."""
from __future__ import annotations

import hashlib

from app.config import settings
from app.models import Order
from app.payments.base import PaymentInit

NAME = "click"


def is_enabled() -> bool:
    return bool(settings.click_service_id and settings.click_merchant_id and settings.click_secret_key)


def init_payment(order: Order) -> PaymentInit:
    amount = f"{order.total:.2f}"
    url = (
        "https://my.click.uz/services/pay"
        f"?service_id={settings.click_service_id}"
        f"&merchant_id={settings.click_merchant_id}"
        f"&amount={amount}"
        f"&transaction_param={order.id}"
        f"&return_url={settings.public_url.rstrip('/')}/?order={order.id}"
    )
    return PaymentInit(url=url, provider=NAME)


def _md5(*parts: str) -> str:
    return hashlib.md5("".join(str(p) for p in parts).encode()).hexdigest()


def _sign_prepare(data: dict) -> str:
    return _md5(
        data.get("click_trans_id", ""),
        data.get("service_id", ""),
        settings.click_secret_key,
        data.get("merchant_trans_id", ""),
        data.get("amount", ""),
        data.get("action", ""),
        data.get("sign_time", ""),
    )


def _sign_complete(data: dict) -> str:
    return _md5(
        data.get("click_trans_id", ""),
        data.get("service_id", ""),
        settings.click_secret_key,
        data.get("merchant_trans_id", ""),
        data.get("merchant_prepare_id", ""),
        data.get("amount", ""),
        data.get("action", ""),
        data.get("sign_time", ""),
    )


def handle_prepare(data: dict) -> dict:
    base = {
        "click_trans_id": data.get("click_trans_id"),
        "merchant_trans_id": data.get("merchant_trans_id"),
    }
    if not is_enabled():
        return {**base, "error": -8, "error_note": "provider disabled"}
    if _sign_prepare(data) != str(data.get("sign_string", "")).lower():
        return {**base, "error": -1, "error_note": "SIGN CHECK FAILED"}
    return {**base, "merchant_prepare_id": int(data.get("merchant_trans_id", 0) or 0), "error": 0, "error_note": "Success"}


def handle_complete(data: dict) -> tuple[bool, int | None, str]:
    """Возвращает (успех, id заказа, текст ошибки)."""
    if not is_enabled():
        return False, None, "provider disabled"
    if _sign_complete(data) != str(data.get("sign_string", "")).lower():
        return False, None, "SIGN CHECK FAILED"
    try:
        order_id = int(data.get("merchant_trans_id", 0))
    except (TypeError, ValueError):
        return False, None, "bad order id"
    if int(data.get("error", 0) or 0) < 0:
        return False, order_id, "payment cancelled"
    return True, order_id, ""
