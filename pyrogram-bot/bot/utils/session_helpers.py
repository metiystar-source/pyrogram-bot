"""
session_helpers.py

Async context manager and decorator for database session management.

Eliminates the repetitive `async with async_session_factory() as session:`
pattern that appears 15+ times across the codebase.

Usage:
    from bot.utils.session_helpers import db_session

    # As a context manager
    async with db_session() as session:
        repo = UserRepository(session)
        user = await repo.get_by_telegram_id(123)

    # As a decorator
    @with_db_session
    async def get_user(user_id: int, session: AsyncSession) -> User:
        repo = UserRepository(session)
        return await repo.get_by_telegram_id(user_id)

SOLID:
- Single Responsibility: only manages session lifecycle
- DRY: eliminates repeated session creation boilerplate
"""

from contextlib import asynccontextmanager
from functools import wraps
from typing import Any, AsyncGenerator, Callable, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.database import async_session_factory
from bot.core.logger import logger

T = TypeVar('T')


@asynccontextmanager
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager that yields a database session.

    Automatically commits on success, rolls back on error,
    and always closes the session.

    Usage:
        async with db_session() as session:
            repo = UserRepository(session)
            user = await repo.get_by_telegram_id(123)
    """
    session = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


def with_db_session(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Decorator that injects a database session into an async function.

    The decorated function should accept `session: AsyncSession` as
    one of its parameters.

    Usage:
        @with_db_session
        async def get_user(user_id: int, session: AsyncSession) -> User:
            repo = UserRepository(session)
            return await repo.get_by_telegram_id(user_id)
    """
    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        async with db_session() as session:
            return await func(*args, session=session, **kwargs)

    return wrapper
