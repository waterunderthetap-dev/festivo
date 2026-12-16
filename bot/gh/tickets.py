"""Учёт билетов без сервера: заказы лежат в data/orders.json в репозитории.

Бот записывает заказ при подтверждении оплаты и отмечает «использован» на входе.
Так билет нельзя пропустить дважды, а проверка помнит всё после перезапуска.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

MAX_ORDERS = 5000  # файл остаётся небольшим: старые погашенные заказы уходят в архив


def clean_code(raw: str) -> str:
    """«#abvsfbjw-w2x3zc», «/check ABVSFBJW» и т.п. -> «ABVSFBJW-W2X3ZC»."""
    text = (raw or "").strip().upper()
    text = text.replace("#", "").replace(" ", "")
    return re.sub(r"[^A-Z0-9-]", "", text)


def split_code(raw: str) -> tuple[str, str | None]:
    """Возвращает (id заказа, подпись или None)."""
    code = clean_code(raw)
    if "-" in code:
        order_id, _, signature = code.partition("-")
        return order_id.lower(), signature or None
    return code.lower(), None


def find_order(orders: list[dict], order_id: str) -> dict | None:
    return next((o for o in orders if str(o.get("id", "")).lower() == order_id.lower()), None)


def add_order(
    orders: list[dict],
    *,
    order_id: str,
    event_id: int,
    event_title: str,
    qty: int,
    buyer_id: int,
    buyer_name: str,
    code: str,
    amount: int,
) -> list[dict]:
    """Идемпотентно: повторное подтверждение не создаёт дубль."""
    if find_order(orders, order_id):
        return orders
    orders.append(
        {
            "id": order_id.lower(),
            "event_id": event_id,
            "event": event_title,
            "qty": qty,
            "used": 0,
            "buyer_id": buyer_id,
            "buyer": buyer_name,
            "code": code,
            "amount": amount,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "scans": [],
        }
    )
    return orders[-MAX_ORDERS:]


def redeem(orders: list[dict], order_id: str, *, by: int, count: int = 1) -> dict[str, Any]:
    """Погашает count мест. Возвращает статус и актуальные цифры.

    status: ok | all_used | not_found
    """
    order = find_order(orders, order_id)
    if not order:
        return {"status": "not_found"}
    left = int(order["qty"]) - int(order.get("used", 0))
    if left <= 0:
        last = (order.get("scans") or [{}])[-1].get("at", "")
        return {"status": "all_used", "order": order, "left": 0, "last": last}
    take = max(1, min(count, left))
    order["used"] = int(order.get("used", 0)) + take
    order.setdefault("scans", []).append(
        {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": by, "count": take}
    )
    return {"status": "ok", "order": order, "left": left - take, "took": take}


def peek(orders: list[dict], order_id: str) -> dict[str, Any]:
    """Только посмотреть, без погашения."""
    order = find_order(orders, order_id)
    if not order:
        return {"status": "not_found"}
    left = int(order["qty"]) - int(order.get("used", 0))
    return {"status": "all_used" if left <= 0 else "ok", "order": order, "left": left}
