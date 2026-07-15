"""
test_config_edge_cases.py

Tests for configuration validation and edge cases.

Tests:
- Missing required environment variables
- Invalid values
- Type coercion
- Default values
- Production vs development behavior
"""

import os
import pytest
from unittest.mock import patch

from bot.core.config import Settings


class TestConfigValidation:

    def _clean_env(self, *keys):
        """Remove specific keys from environment."""
        saved = {}
        for key in keys:
            if key in os.environ:
                saved[key] = os.environ.pop(key)
        return saved

    def _restore_env(self, saved):
        """Restore environment variables."""
        for key, value in saved.items():
            os.environ[key] = value

    def test_valid_config_loads(self):
        """A fully valid config should load without errors."""
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.BOT_TOKEN == '123456789:AAExampleBotToken'
        assert settings.API_ID == 1234567

    def test_missing_bot_token_raises(self):
        saved = self._clean_env('BOT_TOKEN')
        try:
            with pytest.raises(Exception):
                Settings(
                    API_ID=1234567,
                    API_HASH='abcdef1234567890abcdef1234567890',
                    DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
                    BOT_OWNER_ID=123456789,
                )
        finally:
            self._restore_env(saved)

    def test_missing_api_id_raises(self):
        saved = self._clean_env('API_ID')
        try:
            with pytest.raises(Exception):
                Settings(
                    BOT_TOKEN='123456789:AAExampleBotToken',
                    API_HASH='abcdef1234567890abcdef1234567890',
                    DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
                    BOT_OWNER_ID=123456789,
                )
        finally:
            self._restore_env(saved)

    def test_missing_database_url_raises(self):
        saved = self._clean_env('DATABASE_URL')
        try:
            with pytest.raises(Exception):
                Settings(
                    BOT_TOKEN='123456789:AAExampleBotToken',
                    API_ID=1234567,
                    API_HASH='abcdef1234567890abcdef1234567890',
                    BOT_OWNER_ID=123456789,
                )
        finally:
            self._restore_env(saved)

    def test_missing_owner_id_raises(self):
        saved = self._clean_env('BOT_OWNER_ID')
        try:
            with pytest.raises(Exception):
                Settings(
                    BOT_TOKEN='123456789:AAExampleBotToken',
                    API_ID=1234567,
                    API_HASH='abcdef1234567890abcdef1234567890',
                    DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
                )
        finally:
            self._restore_env(saved)


class TestConfigValidators:

    def test_invalid_bot_token_format_raises(self):
        """BOT_TOKEN must contain a colon."""
        with pytest.raises(Exception):
            Settings(
                BOT_TOKEN='invalid_token_no_colon',
                API_ID=1234567,
                API_HASH='abcdef1234567890abcdef1234567890',
                DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
                BOT_OWNER_ID=123456789,
            )

    def test_invalid_database_url_scheme_raises(self):
        """DATABASE_URL must use postgresql+asyncpg:// scheme."""
        with pytest.raises(Exception):
            Settings(
                BOT_TOKEN='123456789:AAExampleBotToken',
                API_ID=1234567,
                API_HASH='abcdef1234567890abcdef1234567890',
                DATABASE_URL='mysql://user:pass@localhost:5432/db',
                BOT_OWNER_ID=123456789,
            )

    def test_sqlite_database_url_raises(self):
        with pytest.raises(Exception):
            Settings(
                BOT_TOKEN='123456789:AAExampleBotToken',
                API_ID=1234567,
                API_HASH='abcdef1234567890abcdef1234567890',
                DATABASE_URL='sqlite:///test.db',
                BOT_OWNER_ID=123456789,
            )


class TestConfigDefaults:

    def _clean_env(self, *keys):
        """Remove specific keys from environment."""
        saved = {}
        for key in keys:
            if key in os.environ:
                saved[key] = os.environ.pop(key)
        return saved

    def _restore_env(self, saved):
        """Restore environment variables."""
        for key, value in saved.items():
            os.environ[key] = value

    def test_environment_defaults_to_development(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.ENVIRONMENT == 'development'

    def test_log_level_defaults_to_info(self):
        """LOG_LEVEL should default to INFO when not set in env."""
        saved = self._clean_env('LOG_LEVEL')
        try:
            settings = Settings(
                _env_file=None,  # Don't read from .env file
                BOT_TOKEN='123456789:AAExampleBotToken',
                API_ID=1234567,
                API_HASH='abcdef1234567890abcdef1234567890',
                DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
                BOT_OWNER_ID=123456789,
            )
            assert settings.LOG_LEVEL == 'INFO'
        finally:
            self._restore_env(saved)

    def test_rate_limit_defaults(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.RATE_LIMIT_ENABLED is True
        assert settings.RATE_LIMIT_WINDOW == 60
        assert settings.RATE_LIMIT_MAX == 20

    def test_redis_defaults_to_disabled(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.REDIS_ENABLED is False
        assert settings.REDIS_URL == ''

    def test_db_pool_defaults(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.DB_POOL_SIZE == 5
        assert settings.DB_MAX_OVERFLOW == 10
        assert settings.DB_POOL_TIMEOUT == 30

    def test_auto_restart_defaults(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.AUTO_RESTART is True
        assert settings.MAX_RESTART_ATTEMPTS == 5
        assert settings.RESTART_DELAY_SECONDS == 10

    def test_health_check_port_default(self):
        settings = Settings(
            BOT_TOKEN='123456789:AAExampleBotToken',
            API_ID=1234567,
            API_HASH='abcdef1234567890abcdef1234567890',
            DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/db',
            BOT_OWNER_ID=123456789,
        )
        assert settings.HEALTH_CHECK_PORT == 8080


class TestConfigDerivedProperties:

    def _make_settings(self, **overrides):
        defaults = {
            'BOT_TOKEN': '123456789:AAExampleBotToken',
            'API_ID': 1234567,
            'API_HASH': 'abcdef1234567890abcdef1234567890',
            'DATABASE_URL': 'postgresql+asyncpg://user:pass@localhost:5432/db',
            'BOT_OWNER_ID': 123456789,
        }
        defaults.update(overrides)
        return Settings(**defaults)

    def test_is_production(self):
        settings = self._make_settings(ENVIRONMENT='production')
        assert settings.is_production is True
        assert settings.is_development is False

    def test_is_development(self):
        settings = self._make_settings(ENVIRONMENT='development')
        assert settings.is_development is True
        assert settings.is_production is False

    def test_use_webhook_false_when_empty(self):
        settings = self._make_settings()
        assert settings.use_webhook is False

    def test_use_webhook_true_when_set(self):
        settings = self._make_settings(WEBHOOK_URL='https://example.com/webhook')
        assert settings.use_webhook is True


class TestConfigInvalidValues:

    def _make_settings(self, **overrides):
        defaults = {
            'BOT_TOKEN': '123456789:AAExampleBotToken',
            'API_ID': 1234567,
            'API_HASH': 'abcdef1234567890abcdef1234567890',
            'DATABASE_URL': 'postgresql+asyncpg://user:pass@localhost:5432/db',
            'BOT_OWNER_ID': 123456789,
        }
        defaults.update(overrides)
        return Settings(**defaults)

    def test_invalid_environment_raises(self):
        with pytest.raises(Exception):
            self._make_settings(ENVIRONMENT='staging')

    def test_invalid_log_level_raises(self):
        with pytest.raises(Exception):
            self._make_settings(LOG_LEVEL='VERBOSE')

    def test_api_id_as_string_fails(self):
        """API_ID should be an integer."""
        with pytest.raises(Exception):
            self._make_settings(API_ID='not_a_number')
