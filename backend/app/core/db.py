from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


_engine = create_async_engine(get_settings().database_url)
_session_factory = async_sessionmaker(_engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with _session_factory() as session:
        yield session


async def init_db() -> None:
    """Creates all tables (idempotent) and bootstraps the single default
    user row this single-user tool operates as. Deferred imports so the
    model modules — which import `Base` from here — don't create a circular
    import at module load time.
    """
    from app.models.google_credentials import GoogleCredentials  # noqa: F401
    from app.models.user import DEFAULT_USER_ID, User

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with _session_factory() as session:
        if await session.get(User, DEFAULT_USER_ID) is None:
            session.add(User(id=DEFAULT_USER_ID))
            await session.commit()
