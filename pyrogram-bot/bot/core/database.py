"""
database.py

Async database setup using SQLAlchemy 2.0 + asyncpg.

Features:
- Async engine with connection pooling
- Async session factory
- Base model class for all models
- Graceful shutdown (dispose engine)

SOLID:
- Single Responsibility: only manages database connections
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from bot.core.config import settings
from bot.core.logger import logger


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


# ============================================
# Engine & Session Factory
# ============================================

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.is_development,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_pre_ping=True,
    pool_recycle=3600,  # Recycle connections after 1 hour
    connect_args={
        'server_settings': {
            'statement_timeout': str(settings.DB_STATEMENT_TIMEOUT),
        },
        'command_timeout': settings.DB_POOL_TIMEOUT,
    },
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def init_db() -> None:
    """
    Initialize the database:
    - Create tables if they don't exist (development only)
    - In production, use Alembic migrations instead
    - Initialize default settings
    """
    logger.info('Initializing database...')

    if settings.is_development:
        # Auto-create tables in development
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info('Database tables created (development mode)')
    else:
        # In production, migrations should be run separately
        logger.info('Production mode: ensure migrations are run')

    # Initialize default settings
    await _initialize_default_settings()

    logger.info('Database initialized')


async def _initialize_default_settings() -> None:
    """Initialize default settings if they don't exist."""
    try:
        async with async_session_factory() as session:
            from bot.services.setting_service import SettingService
            service = SettingService(session)
            created = await service.initialize_defaults()
            if created > 0:
                logger.info('Default settings initialized', count=created)
    except Exception as e:
        logger.warning(
            'Failed to initialize default settings',
            error=str(e),
            exc_info=True,
        )


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get an async database session.

    Yields a session and ensures it's closed after use.
    Used as a dependency in services.
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def close_db() -> None:
    """Dispose of the database engine. Call on shutdown."""
    logger.info('Closing database connections...')
    await engine.dispose()
    logger.info('Database connections closed')
