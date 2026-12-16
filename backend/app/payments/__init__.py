"""Реестр провайдеров: добавить новый — зарегистрировать здесь."""
from app.payments import click, payme
from app.payments.base import PaymentInit
from app.models import Order


def available_providers() -> list[str]:
    names = ["manual"]
    if click.is_enabled():
        names.append("click")
    if payme.is_enabled():
        names.append("payme")
    return names


def init_payment(order: Order, provider: str) -> PaymentInit:
    if provider == "click" and click.is_enabled():
        return click.init_payment(order)
    if provider == "payme" and payme.is_enabled():
        return payme.init_payment(order)
    return PaymentInit(
        provider="manual",
        instructions="Переведите сумму на карту и загрузите чек в приложении.",
    )
