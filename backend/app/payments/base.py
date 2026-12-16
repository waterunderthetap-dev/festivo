"""Общий интерфейс платёжного провайдера: добавить новый — один файл."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.models import Order


@dataclass
class PaymentInit:
    """Что вернуть клиенту, чтобы он ушёл платить."""
    url: str | None = None
    params: dict | None = None
    provider: str = "manual"
    instructions: str | None = None


class Provider(Protocol):
    name: str

    def is_enabled(self) -> bool: ...

    def init_payment(self, order: Order) -> PaymentInit: ...
