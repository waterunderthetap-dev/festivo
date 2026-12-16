"""Вебхуки платёжных провайдеров. Подпись проверяется всегда."""
from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.payments import click, payme
from app.services.orders import confirm_payment

router = APIRouter(prefix="/api/payments", tags=["payments"])


@router.post("/click/prepare")
async def click_prepare(request: Request):
    data = dict(await request.form())
    return click.handle_prepare(data)


@router.post("/click/complete")
async def click_complete(request: Request, session: AsyncSession = Depends(get_session)):
    data = dict(await request.form())
    ok, order_id, error = click.handle_complete(data)
    base = {
        "click_trans_id": data.get("click_trans_id"),
        "merchant_trans_id": data.get("merchant_trans_id"),
        "merchant_confirm_id": data.get("merchant_prepare_id"),
    }
    if not ok or not order_id:
        return {**base, "error": -1, "error_note": error or "failed"}
    try:
        await confirm_payment(session, order_id, "click", str(data.get("click_trans_id")))
    except Exception:
        return {**base, "error": -8, "error_note": "internal"}
    return {**base, "error": 0, "error_note": "Success"}


@router.post("/payme")
async def payme_webhook(
    request: Request,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
):
    body = await request.json()
    msg_id = body.get("id")
    if not payme.check_auth(authorization):
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": payme.ERR_AUTH, "message": "Auth failed"}}

    async def confirm(order_id: int) -> None:
        await confirm_payment(session, order_id, "payme", None)

    return await payme.handle(session, body, confirm)
