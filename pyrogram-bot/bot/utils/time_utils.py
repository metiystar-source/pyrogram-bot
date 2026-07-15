"""
time_utils.py

Time-related utilities to replace deprecated datetime.utcnow().

Python 3.12+ deprecates datetime.utcnow() in favor of
datetime.now(timezone.utc). This module provides drop-in
replacements that are timezone-aware and future-proof.

Usage:
    from bot.utils.time_utils import utcnow, utc_timestamp

    timestamp = utcnow()  # timezone-aware datetime
    iso = utc_timestamp()  # ISO format string
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """
    Return the current UTC time as a timezone-aware datetime.

    This replaces the deprecated datetime.utcnow().
    The returned datetime has tzinfo set to timezone.utc.

    Returns:
        Timezone-aware datetime in UTC
    """
    return datetime.now(timezone.utc)


def utc_timestamp() -> str:
    """
    Return the current UTC time as an ISO 8601 string.

    Returns:
        ISO format string like '2024-01-01T12:00:00+00:00'
    """
    return datetime.now(timezone.utc).isoformat()


def to_naive_utc(dt: datetime) -> datetime:
    """
    Convert a timezone-aware datetime to naive UTC.

    Useful for backward compatibility with databases or APIs
    that expect naive datetimes.

    Args:
        dt: A timezone-aware datetime

    Returns:
        Naive datetime in UTC
    """
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=None)
