import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.db import get_session
from app.deps import current_user
from app.models import Order, User
from app.payments import init_payment
from app.schemas import OrderIn
from app.serializers import order_out
from app.services import notify
from app.services.media import public_url, save_upload
from app.services.orders import (
    OrderError,
    confirm_payment,
    create_order,
    get_order,
    mark_review,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("")
async def create(
    payload: OrderIn,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    try:
        order = await create_order(session, user, payload)
    except OrderError as exc:
        raise HTTPException(status_code=409, detail={"code": exc.code, "message": exc.message})

    payment = init_payment(order, payload.provider)
    return {
        "order": order_out(order, user.language),
        "payment": {
            "provider": payment.provider,
            "url": payment.url,
            "instructions": payment.instructions,
        },
    }


@router.get("/mine")
async def mine(
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    orders = (
        await session.execute(
            select(Order)
            .where(Order.user_id == user.id)
            .options(selectinload(Order.items), selectinload(Order.tickets))
            .order_by(Order.id.desc())
            .limit(50)
        )
    ).scalars().all()
    return {"items": [order_out(o, user.language) for o in orders]}


@router.get("/{order_id}")
async def one(
    order_id: int,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    try:
        order = await get_order(session, order_id)
    except OrderError:
        raise HTTPException(status_code=404, detail="order not found")
    if order.user_id != user.id and user.role == "user":
        raise HTTPException(status_code=403, detail="forbidden")
    return order_out(order, user.language)


@router.post("/{order_id}/receipt")
async def upload_receipt(
    order_id: int,
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    """Резервный сценарий: перевод на карту + чек, подтверждает админ."""
    try:
        order = await get_order(session, order_id)
    except OrderError:
        raise HTTPException(status_code=404, detail="order not found")
    if order.user_id != user.id:
        raise HTTPException(status_code=403, detail="forbidden")
    if order.status == "paid":
        return {"status": "paid", "order": order_out(order, user.language)}

    saved = await save_upload(file)
    order = await mark_review(session, order, saved["url"])

    caption = (
        f"🧾 <b>Чек на проверку</b>\nЗаказ #{order.id}\n"
        f"Сумма: {order.total:,} {order.currency}\n"
        f"Пользователь: @{user.username or user.id}"
    ).replace(",", " ")
    for admin_id in settings.admin_id_list:
        await notify.send_photo(admin_id, saved["url"], caption)
        await notify.send_message(
            admin_id,
            f"Подтвердить оплату: /pay {order.id}\nОтклонить: /cancel {order.id}",
        )

    return {"status": order.status, "order": order_out(order, user.language)}
