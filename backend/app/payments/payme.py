"""Payme (Paycom) JSON-RPC: минимально достаточная, но корректная реализация."""
from __future__ import annotations

import base64
import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Order
from app.payments.base import PaymentInit

NAME = "payme"

# Коды ошибок Payme
ERR_AUTH = -32504
ERR_ORDER_NOT_FOUND = -31050
ERR_AMOUNT = -31001
ERR_CANT_PERFORM = -31008
ERR_TX_NOT_FOUND = -31003


def is_enabled() -> bool:
    return bool(settings.payme_merchant_id and settings.payme_key)


def init_payment(order: Order) -> PaymentInit:
    raw = f"m={settings.payme_merchant_id};ac.order_id={order.id};a={order.total * 100}"
    encoded = base64.b64encode(raw.encode()).decode()
    return PaymentInit(url=f"https://checkout.paycom.uz/{encoded}", provider=NAME)


def check_auth(authorization: str | None) -> bool:
    if not authorization or not authorization.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(authorization[6:]).decode()
    except Exception:
        return False
    login, _, key = decoded.partition(":")
    return login == "Paycom" and key == settings.payme_key


def _error(msg_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def _result(msg_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


async def _get_order(session: AsyncSession, account: dict) -> Order | None:
    try:
        order_id = int(account.get("order_id"))
    except (TypeError, ValueError):
        return None
    return await session.get(Order, order_id)


async def handle(session: AsyncSession, body: dict, confirm_cb) -> dict:
    """confirm_cb(order_id) подтверждает оплату (идемпотентно)."""
    msg_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    if method == "CheckPerformTransaction":
        order = await _get_order(session, params.get("account") or {})
        if not order:
            return _error(msg_id, ERR_ORDER_NOT_FOUND, "Order not found")
        if int(params.get("amount", 0)) != order.total * 100:
            return _error(msg_id, ERR_AMOUNT, "Incorrect amount")
        return _result(msg_id, {"allow": True})

    if method == "CreateTransaction":
        order = await _get_order(session, params.get("account") or {})
        if not order:
            return _error(msg_id, ERR_ORDER_NOT_FOUND, "Order not found")
        if order.status == "paid":
            return _error(msg_id, ERR_CANT_PERFORM, "Already paid")
        tx_id = params.get("id")
        order.payment_ref = tx_id
        order.status = "pending"
        order.provider = NAME
        await session.commit()
        return _result(msg_id, {"create_time": int(time.time() * 1000), "transaction": str(order.id), "state": 1})

    if method == "PerformTransaction":
        order = await session.scalar(
            select(Order).where(Order.payment_ref == params.get("id")).with_for_update()
        )
        if not order:
            return _error(msg_id, ERR_TX_NOT_FOUND, "Transaction not found")
        await confirm_cb(order.id)
        return _result(msg_id, {"perform_time": int(time.time() * 1000), "transaction": str(order.id), "state": 2})

    if method == "CancelTransaction":
        order = await session.scalar(select(Order).where(Order.payment_ref == params.get("id")))
        if not order:
            return _error(msg_id, ERR_TX_NOT_FOUND, "Transaction not found")
        if order.status != "paid":
            order.status = "cancelled"
            await session.commit()
        return _result(msg_id, {"cancel_time": int(time.time() * 1000), "transaction": str(order.id), "state": -1})

    if method == "CheckTransaction":
        order = await session.scalar(select(Order).where(Order.payment_ref == params.get("id")))
        if not order:
            return _error(msg_id, ERR_TX_NOT_FOUND, "Transaction not found")
        state = 2 if order.status == "paid" else 1
        return _result(msg_id, {"create_time": 0, "perform_time": 0, "cancel_time": 0, "transaction": str(order.id), "state": state})

    return _error(msg_id, -32601, "Method not found")
