"""Async SQLAlchemy engine, session factory, and startup bootstrap.

This is the one Postgres-backed store the app uses — solely to persist the
connected Google OAuth credential (see :mod:`app.models.google_credentials`)
against a single bootstrapped application user (see :mod:`app.models.user`).
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class every SQLAlchemy model in this app inherits from."""


_engine = create_async_engine(get_settings().database_url)
_session_factory = async_sessionmaker(_engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a request-scoped database session.

    Intended for use via ``Depends(get_db)`` on any route that needs
    database access. The session is closed automatically once the request
    finishes, regardless of whether it succeeded or raised.

    :return: A generator yielding a single open session for the request's lifetime.
    :rtype: collections.abc.AsyncGenerator[sqlalchemy.ext.asyncio.AsyncSession, None]
    """
    async with _session_factory() as session:
        yield session


async def init_db() -> None:
    """Creates all tables (idempotent) and bootstraps the single default
    user row this single-user tool operates as.

    Meant to be called once, from the FastAPI app's lifespan startup hook
    (see :mod:`app.main`). Uses ``Base.metadata.create_all`` rather than a
    migration tool — acceptable for a schema this small with no production
    data to migrate; revisit with Alembic if that stops being true.

    Deferred imports so the model modules — which import :class:`Base` from
    here — don't create a circular import at module load time.

    :return: None
    :rtype: None
    """
    from app.models.google_credentials import GoogleCredentials  # noqa: F401
    from app.models.user import DEFAULT_USER_ID, User

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with _session_factory() as session:
        if await session.get(User, DEFAULT_USER_ID) is None:
            session.add(User(id=DEFAULT_USER_ID))
            await session.commit()
