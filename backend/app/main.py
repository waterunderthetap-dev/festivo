"""FastAPI-приложение: API для Mini App, вебхуки оплат, раздача медиа."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

import asyncio
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import init_models
from app.routers import admin, auth, events, orders, payments, scan, support, tickets, venues

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("festivo")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.media_dir).mkdir(parents=True, exist_ok=True)
    try:
        await init_models()  # create_all идемпотентен; Alembic — для тонких миграций
        log.info("db ready")
    except Exception as exc:  # не валим контейнер: дадим healthcheck шанс
        log.error("db init failed: %s", exc)
    yield


app = FastAPI(title="Festivo API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Mini App живёт на том же домене, но пусть работает и локально
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, events.router, orders.router, tickets.router, scan.router, support.router, payments.router, admin.router, venues.router):
    app.include_router(router)


# --------------------------------------------------------------- защита от флуда
_RATE: dict[str, list[float]] = {}


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Простой лимит по пользователю (или IP). Redis не обязателен."""
    if request.url.path in ("/api/health",) or settings.rate_limit_per_minute <= 0:
        return await call_next(request)

    key = request.headers.get("X-Init-Data", "")[-32:] or (request.client.host if request.client else "anon")
    now_ts = time.time()
    stamps = [t for t in _RATE.get(key, []) if now_ts - t < 60]
    if len(stamps) >= settings.rate_limit_per_minute:
        return JSONResponse({"detail": "too many requests"}, status_code=429)
    stamps.append(now_ts)
    _RATE[key] = stamps
    if len(_RATE) > 5000:  # не даём словарю расти бесконечно
        for old_key in list(_RATE)[:1000]:
            _RATE.pop(old_key, None)
    return await call_next(request)


# --------------------------------------------------------------- алерты админам
_ALERT_LAST: dict[str, float] = {}


async def _alert_admins(text: str) -> None:
    """Пишет админам в Telegram при серверной ошибке. Не чаще раза в минуту на тип."""
    from app.services import notify

    key = text[:60]
    now_ts = time.time()
    if now_ts - _ALERT_LAST.get(key, 0) < 60:
        return
    _ALERT_LAST[key] = now_ts
    for admin_id in settings.admin_id_list:
        try:
            await notify.send_message(admin_id, f"🚨 <b>Ошибка Festivo</b>\n<code>{text[:900]}</code>")
        except Exception:
            pass


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    log.exception("unhandled error on %s: %s", request.url.path, exc)
    if settings.alerts_enabled:
        asyncio.create_task(_alert_admins(f"{request.method} {request.url.path}: {exc!r}"))
    return JSONResponse({"detail": "internal error"}, status_code=500)

media_path = Path(settings.media_dir)
media_path.mkdir(parents=True, exist_ok=True)
app.mount(settings.media_url, StaticFiles(directory=str(media_path)), name="media")


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "app": settings.app_name}
