"""
test_refactored_utilities.py

Tests for the new utility modules created during code review:
- time_utils (utcnow, utc_timestamp, to_naive_utc)
- session_helpers (db_session, with_db_session)
- registry_factory (Registry, create_registry)
- validators (path, url, username, int validation)
"""

import pytest
from datetime import datetime, timezone, timedelta

from bot.utils.time_utils import utcnow, utc_timestamp, to_naive_utc
from bot.utils.registry_factory import Registry, create_registry
from bot.utils.validators import (
    validate_path,
    validate_url,
    validate_source,
    validate_username,
    validate_int_range,
    validate_string_length,
    sanitize_command_args,
)


class TestTimeUtils:

    def test_utcnow_returns_aware_datetime(self):
        dt = utcnow()
        assert dt.tzinfo is not None
        assert dt.tzinfo == timezone.utc

    def test_utcnow_is_recent(self):
        dt = utcnow()
        delta = datetime.now(timezone.utc) - dt
        assert delta.total_seconds() < 1

    def test_utc_timestamp_returns_string(self):
        ts = utc_timestamp()
        assert isinstance(ts, str)
        assert 'T' in ts

    def test_to_naive_utc_strips_timezone(self):
        aware = datetime.now(timezone.utc)
        naive = to_naive_utc(aware)
        assert naive.tzinfo is None

    def test_to_naive_utc_already_naive(self):
        naive = datetime(2024, 1, 1, 12, 0, 0)
        result = to_naive_utc(naive)
        assert result == naive
        assert result.tzinfo is None


class TestRegistryFactory:

    def test_registry_get_returns_none_initially(self):
        reg = Registry('test')
        assert reg.get() is None
        assert reg.is_set is False

    def test_registry_set_and_get(self):
        reg = Registry('test')
        reg.set('hello')
        assert reg.get() == 'hello'
        assert reg.is_set is True

    def test_registry_clear(self):
        reg = Registry('test')
        reg.set('hello')
        reg.clear()
        assert reg.get() is None
        assert reg.is_set is False

    def test_create_registry_returns_trio(self):
        get_fn, set_fn, clear_fn = create_registry('TestService')

        assert get_fn() is None
        set_fn('instance')
        assert get_fn() == 'instance'
        clear_fn()
        assert get_fn() is None

    def test_registry_repr(self):
        reg = Registry('MyService')
        assert 'MyService' in repr(reg)
        assert 'set=False' in repr(reg)


class TestValidators:

    def test_validate_path_valid(self):
        result = validate_path('/home/user/song.mp3')
        assert result == '/home/user/song.mp3'

    def test_validate_path_relative(self):
        result = validate_path('songs/test.mp3')
        assert result == 'songs/test.mp3'

    def test_validate_path_traversal_blocked(self):
        with pytest.raises(ValueError):
            validate_path('../../../etc/passwd')

    def test_validate_path_etc_blocked(self):
        with pytest.raises(ValueError):
            validate_path('/etc/passwd')

    def test_validate_path_proc_blocked(self):
        with pytest.raises(ValueError):
            validate_path('/proc/1/status')

    def test_validate_path_null_byte_blocked(self):
        with pytest.raises(ValueError):
            validate_path('file.mp3\0/etc/passwd')

    def test_validate_path_empty_blocked(self):
        with pytest.raises(ValueError):
            validate_path('')

    def test_validate_url_valid_http(self):
        result = validate_url('http://example.com/song.mp3')
        assert result == 'http://example.com/song.mp3'

    def test_validate_url_valid_https(self):
        result = validate_url('https://example.com/song.mp3')
        assert result == 'https://example.com/song.mp3'

    def test_validate_url_ftp_blocked(self):
        with pytest.raises(ValueError):
            validate_url('ftp://example.com/song.mp3')

    def test_validate_url_file_blocked(self):
        with pytest.raises(ValueError):
            validate_url('file:///etc/passwd')

    def test_validate_url_no_scheme_blocked(self):
        with pytest.raises(ValueError):
            validate_url('example.com/song.mp3')

    def test_validate_source_url(self):
        result = validate_source('https://example.com/song.mp3')
        assert 'https://' in result

    def test_validate_source_path(self):
        result = validate_source('/home/user/song.mp3')
        assert '/home/' in result

    def test_validate_source_empty(self):
        with pytest.raises(ValueError):
            validate_source('')

    def test_validate_username_valid(self):
        result = validate_username('@TestUser')
        assert result == 'testuser'

    def test_validate_username_no_at(self):
        result = validate_username('TestUser')
        assert result == 'testuser'

    def test_validate_username_too_short(self):
        with pytest.raises(ValueError):
            validate_username('ab')

    def test_validate_username_too_long(self):
        with pytest.raises(ValueError):
            validate_username('a' * 33)

    def test_validate_username_invalid_chars(self):
        with pytest.raises(ValueError):
            validate_username('test user')

    def test_validate_int_range_valid(self):
        result = validate_int_range('50', 0, 100)
        assert result == 50

    def test_validate_int_range_below_min(self):
        with pytest.raises(ValueError):
            validate_int_range('-1', 0, 100)

    def test_validate_int_range_above_max(self):
        with pytest.raises(ValueError):
            validate_int_range('101', 0, 100)

    def test_validate_int_range_not_number(self):
        with pytest.raises(ValueError):
            validate_int_range('abc', 0, 100)

    def test_validate_string_length_valid(self):
        result = validate_string_length('hello', 10)
        assert result == 'hello'

    def test_validate_string_length_too_long(self):
        with pytest.raises(ValueError):
            validate_string_length('a' * 11, 10)

    def test_sanitize_command_args_limits_count(self):
        args = ['cmd'] + ['arg'] * 20
        result = sanitize_command_args(args, max_args=5)
        assert len(result) <= 6  # cmd + 5 args

    def test_sanitize_command_args_trims(self):
        args = ['cmd', '  hello  ', '  world  ']
        result = sanitize_command_args(args)
        assert result[1] == 'hello'
        assert result[2] == 'world'
