"""Тестовое окружение: sqlite в памяти, фиктивные секреты."""
import os
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DB_FILE = Path("/tmp") / f"festivo-test-{uuid.uuid4().hex}.sqlite3"

os.environ.update(
    {
        "DATABASE_URL": f"sqlite+aiosqlite:///{DB_FILE}",
        "BOT_TOKEN": "123456:TEST-TOKEN",
        "TICKET_SECRET": "test-ticket-secret",
        "WEBHOOK_SECRET": "test-webhook-secret",
        "OWNER_IDS": "1",
        "ADMIN_IDS": "2",
        "MEDIA_DIR": "/tmp/festivo-media",
        "PUBLIC_URL": "https://example.test",
    }
)

from app.db import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
async def prepare_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest.fixture(autouse=True)
async def clean_tables():
    """Каждый тест начинается с чистой БД."""
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())
    yield


@pytest.fixture
async def session():
    async with SessionLocal() as s:
        yield s


@pytest.fixture
def make_init_data():
    """Собирает валидную строку initData так же, как это делает Telegram."""
    import hashlib
    import hmac
    import json
    import time
    import urllib.parse

    def _build(user_id: int = 1, username: str = "tester", age: int = 0) -> str:
        token = os.environ["BOT_TOKEN"]
        fields = {
            "auth_date": str(int(time.time()) - age),
            "query_id": "AAExample",
            "user": json.dumps({"id": user_id, "first_name": "Test", "username": username}),
        }
        check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
        secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        return urllib.parse.urlencode(fields)

    return _build
