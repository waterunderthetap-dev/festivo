"""Смоук-тесты HTTP-слоя: health, авторизация по initData, события."""
from datetime import timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import Event, TicketType
from app.utils import now_utc


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_health(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True


async def test_events_require_init_data(client):
    response = await client.get("/api/events")
    assert response.status_code == 401


async def test_events_are_filtered_by_status(client, session, make_init_data):
    event = Event(
        slug="published-one",
        title={"ru": "Публичное", "uz": "Ochiq"},
        description={"ru": "Описание"},
        program={},
        starts_at=now_utc() + timedelta(days=3),
        status="published",
        venue_name="Humo Arena",
    )
    hidden = Event(
        slug="hidden-one",
        title={"ru": "Черновик"},
        description={},
        program={},
        starts_at=now_utc() + timedelta(days=5),
        status="draft",
    )
    session.add_all([event, hidden])
    await session.flush()
    session.add(TicketType(event_id=event.id, title={"ru": "Standard"}, price=50000, quantity=10))
    await session.commit()

    headers = {"X-Init-Data": make_init_data(user_id=777), "X-Lang": "ru"}
    response = await client.get("/api/events", headers=headers)
    assert response.status_code == 200
    items = response.json()["items"]
    assert [i["slug"] for i in items] == ["published-one"]
    assert items[0]["title"] == "Публичное"
    assert items[0]["min_price"] == 50000


async def test_session_endpoint(client, make_init_data):
    headers = {"X-Init-Data": make_init_data(user_id=1), "X-Lang": "ru"}
    response = await client.post("/api/auth/session", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["me"]["id"] == 1
    assert body["me"]["role"] == "owner"  # ADMIN_IDS=1 в тестах
    assert "brand_name" in body["settings"]
    assert "manual" in body["providers"]


async def test_qr_png(client):
    response = await client.get("/api/tickets/qr/abc.def.png")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content[:4] == b"\x89PNG"
