"""
validators.py

Input validation utilities for user-provided data.

Provides:
- Path validation (prevents path traversal)
- URL validation
- Username validation
- Integer range validation
- String length validation

These are used by command handlers to sanitize user input
before passing it to services.

SOLID:
- Single Responsibility: only validates input
"""

import os
import re
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse


# Maximum lengths for user input
MAX_SOURCE_LENGTH = 2048
MAX_USERNAME_LENGTH = 32
MAX_TITLE_LENGTH = 500
MAX_COMMAND_ARGS = 10


def validate_path(path: str) -> str:
    """
    Validate a file path to prevent path traversal attacks.

    Blocks:
    - .. (parent directory traversal)
    - Absolute paths starting with /etc, /proc, /sys, /dev
    - Null bytes

    Args:
        path: The file path to validate

    Returns:
        The validated path

    Raises:
        ValueError: If the path is invalid or dangerous
    """
    if not path or len(path) > MAX_SOURCE_LENGTH:
        raise ValueError('مسیر نامعتبر است')

    # Block null bytes
    if '\0' in path:
        raise ValueError('مسیر نامعتبر است')

    # Normalize and check for traversal
    normalized = os.path.normpath(path)

    # Block access to sensitive directories
    blocked_prefixes = ('/etc/', '/proc/', '/sys/', '/dev/', '/root/', '/var/log/')
    if any(normalized.startswith(prefix) for prefix in blocked_prefixes):
        raise ValueError('دسترسی به این مسیر مجاز نیست')

    # Block parent traversal for relative paths
    if '..' in Path(normalized).parts:
        raise ValueError('مسیر نامعتبر است')

    return path


def validate_url(url: str) -> str:
    """
    Validate a URL.

    Only allows http and https schemes.

    Args:
        url: The URL to validate

    Returns:
        The validated URL

    Raises:
        ValueError: If the URL is invalid
    """
    if not url or len(url) > MAX_SOURCE_LENGTH:
        raise ValueError('URL نامعتبر است')

    parsed = urlparse(url)

    if parsed.scheme not in ('http', 'https'):
        raise ValueError('فقط پروتکل‌های HTTP و HTTPS مجاز هستند')

    if not parsed.netloc:
        raise ValueError('URL نامعتبر است')

    return url


def validate_source(source: str) -> str:
    """
    Validate a media source (file path or URL).

    Auto-detects whether the source is a URL or file path
    and applies the appropriate validation.

    Args:
        source: The source string (file path or URL)

    Returns:
        The validated source

    Raises:
        ValueError: If the source is invalid
    """
    if not source:
        raise ValueError('منبع خالی است')

    source = source.strip()

    if len(source) > MAX_SOURCE_LENGTH:
        raise ValueError(f'مسیر بیش از حد طولانی است (حداکثر {MAX_SOURCE_LENGTH} کاراکتر)')

    # Check if it's a URL
    if source.startswith(('http://', 'https://')):
        return validate_url(source)

    # Otherwise treat as file path
    return validate_path(source)


def validate_username(username: str) -> str:
    """
    Validate a Telegram username.

    Removes leading @ and converts to lowercase.
    Validates format (alphanumeric + underscores, 5-32 chars).

    Args:
        username: The username to validate

    Returns:
        The cleaned username (without @)

    Raises:
        ValueError: If the username is invalid
    """
    if not username:
        raise ValueError('یوزرنیم خالی است')

    # Remove leading @
    cleaned = username.lstrip('@').strip()

    if len(cleaned) > MAX_USERNAME_LENGTH:
        raise ValueError(f'یوزرنیم بیش از حد طولانی است')

    if len(cleaned) < 5:
        raise ValueError('یوزرنیم باید حداقل ۵ کاراکتر باشد')

    # Telegram usernames: letters, digits, underscores, 5-32 chars
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]{4,31}$', cleaned):
        raise ValueError('فرمت یوزرنیم نامعتبر است')

    return cleaned.lower()


def validate_int_range(
    value: str,
    min_val: int,
    max_val: int,
    name: str = 'مقدار',
) -> int:
    """
    Validate that a string can be parsed as an integer within a range.

    Args:
        value: The string to parse
        min_val: Minimum allowed value (inclusive)
        max_val: Maximum allowed value (inclusive)
        name: Name of the field (for error messages)

    Returns:
        The parsed integer

    Raises:
        ValueError: If the value is not a valid integer or out of range
    """
    try:
        num = int(value)
    except ValueError:
        raise ValueError(f'{name} باید یک عدد صحیح باشد')

    if num < min_val or num > max_val:
        raise ValueError(f'{name} باید بین {min_val} و {max_val} باشد')

    return num


def validate_string_length(
    value: str,
    max_length: int,
    name: str = 'متن',
) -> str:
    """
    Validate that a string is within the maximum length.

    Args:
        value: The string to validate
        max_length: Maximum allowed length
        name: Name of the field (for error messages)

    Returns:
        The validated string

    Raises:
        ValueError: If the string is too long
    """
    if len(value) > max_length:
        raise ValueError(f'{name} بیش از حد طولانی است (حداکثر {max_length} کاراکتر)')

    return value


def sanitize_command_args(command_parts: list[str], max_args: int = MAX_COMMAND_ARGS) -> list[str]:
    """
    Sanitize command arguments.

    - Limits the number of arguments
    - Trims whitespace
    - Limits each argument length

    Args:
        command_parts: The command parts (from message.command)
        max_args: Maximum number of arguments

    Returns:
        List of sanitized arguments
    """
    if len(command_parts) > max_args + 1:  # +1 for the command itself
        command_parts = command_parts[:max_args + 1]

    return [part.strip()[:MAX_SOURCE_LENGTH] for part in command_parts]
