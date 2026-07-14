"""
logger.py

Structured logging setup using structlog + rich.

Features:
- Structured JSON logs in production
- Pretty colored logs in development
- Automatic context (request_id, user_id, etc.)
- Sentry-ready (can be extended)

SOLID:
- Single Responsibility: only configures logging
"""

import logging
import sys

import structlog
from rich.console import Console
from rich.logging import RichHandler

from bot.core.config import settings


def setup_logging() -> structlog.BoundLogger:
    """
    Configure structured logging for the entire application.

    Returns a bound logger that should be used everywhere:
        from bot.core.logger import logger
        logger.info('event', user_id=123)
    """
    # Configure standard library logging
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format='%(message)s',
        handlers=[RichHandler(
            console=Console(stderr=True, force_terminal=settings.is_development),
            show_time=True,
            show_path=False,
            rich_tracebacks=True,
            tracebacks_show_locals=settings.is_development,
        )] if settings.is_development else [logging.StreamHandler(sys.stdout)],
        force=True,
    )

    # Configure structlog
    structlog.configure(
        processors=[
            # Add timestamp
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt='iso'),
            # Stack info for exceptions
            structlog.processors.StackInfoRenderer(),
            # Format exceptions with traceback
            structlog.processors.format_exc_info,
            # Render: JSON in production, console in development
            structlog.dev.ConsoleRenderer(colors=settings.is_development)
            if settings.is_development
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.LOG_LEVEL)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    return structlog.get_logger('bot')


# Global logger instance
logger = setup_logging()
