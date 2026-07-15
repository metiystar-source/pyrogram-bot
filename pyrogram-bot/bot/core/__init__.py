"""
Core module: configuration, database, logging, and bot factory.
"""

from bot.core.config import settings, get_settings
from bot.core.logger import logger
from bot.core.database import (
    Base,
    engine,
    async_session_factory,
    get_session,
    init_db,
    close_db,
)
from bot.core.bot import create_bot, start_bot, stop_bot

__all__ = [
    'settings',
    'get_settings',
    'logger',
    'Base',
    'engine',
    'async_session_factory',
    'get_session',
    'init_db',
    'close_db',
    'create_bot',
    'start_bot',
    'stop_bot',
]
