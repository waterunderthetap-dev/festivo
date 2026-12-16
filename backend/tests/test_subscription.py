"""Обязательная подписка: не блокируем, если Telegram не дал проверить."""
import pytest

from app.services import notify
from app.services.subscription import check_subscription

CHANNELS = [{"username": "zalatie", "title": "Zalatie", "url": "https://t.me/zalatie"}]


def fake(status: str, **extra):
    async def _call(method: str, payload: dict):
        assert method == "getChatMember"
        return {"ok": True, "result": {"status": status, **extra}}

    return _call


@pytest.mark.asyncio
async def test_member_passes(monkeypatch):
    monkeypatch.setattr(notify, "_call", fake("member"))
    state = await check_subscription(11, CHANNELS, force=True)
    assert state["all_joined"] is True
    assert state["channels"][0]["joined"] is True


@pytest.mark.asyncio
async def test_left_blocks(monkeypatch):
    monkeypatch.setattr(notify, "_call", fake("left"))
    state = await check_subscription(12, CHANNELS, force=True)
    assert state["all_joined"] is False
    assert state["channels"][0]["joined"] is False


@pytest.mark.asyncio
async def test_restricted_member_counts(monkeypatch):
    monkeypatch.setattr(notify, "_call", fake("restricted", is_member=True))
    state = await check_subscription(13, CHANNELS, force=True)
    assert state["all_joined"] is True


@pytest.mark.asyncio
async def test_api_error_does_not_block(monkeypatch):
    async def broken(method: str, payload: dict):
        return {"ok": False, "description": "Bad Request: chat not found"}

    monkeypatch.setattr(notify, "_call", broken)
    state = await check_subscription(14, CHANNELS, force=True)
    assert state["all_joined"] is True  # лучше пропустить, чем запереть всех
    assert state["unverified"] is True


@pytest.mark.asyncio
async def test_empty_channels_no_gate():
    state = await check_subscription(15, [], force=True)
    assert state == {"required": False, "all_joined": True, "unverified": False, "channels": []}
