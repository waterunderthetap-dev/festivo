"""Асинхронный движок и сессии SQLAlchemy."""
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
    # Для sqlite (локальные тесты) пул не нужен
    poolclass=None if settings.database_url.startswith("sqlite") else None,
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_models() -> None:
    """Создаёт таблицы, если их нет. В продакшене используется Alembic."""
    from app import models  # noqa: F401  (важно для регистрации метаданных)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
