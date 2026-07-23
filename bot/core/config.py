"""
config.py

Application configuration loaded from environment variables.

Uses pydantic-settings for:
- Type-safe configuration
- Automatic .env loading
- Validation at startup (fail-fast)
- No hardcoded values

SOLID:
- Single Responsibility: only holds configuration
- Open/Closed: new settings can be added by extending the class
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=True,
        extra='ignore'
    )

    # ========================================
    # Bot Configuration
    # ========================================
    BOT_TOKEN: str = Field(..., description='Bot token from @BotFather')
    API_ID: int = Field(..., description='API ID from https://my.telegram.org')
    API_HASH: str = Field(..., description='API hash from https://my.telegram.org')

    # ========================================
    # Database
    # ========================================
    DATABASE_URL: str = Field(
        ...,
        description='PostgreSQL connection URL (asyncpg driver)'
    )

    # ========================================
    # Bot Settings
    # ========================================
    BOT_NAME: str = Field(default='ربات حرفه‌ای', description='Display name')
    BOT_USERNAME: str = Field(default='bot', description='Username without @')
    BOT_OWNER_ID: int = Field(..., description='Telegram user ID of the owner')

    # ========================================
    # Environment
    # ========================================
    ENVIRONMENT: Literal['development', 'production'] = Field(
        default='development',
        description='Runtime environment'
    )

    # ========================================
    # Logging
    # ========================================
    LOG_LEVEL: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] = Field(
        default='INFO',
        description='Minimum log level'
    )

    # ========================================
    # Rate Limiting
    # ========================================
    RATE_LIMIT_ENABLED: bool = Field(default=True, description='Enable rate limiting')
    RATE_LIMIT_WINDOW: int = Field(default=60, description='Window in seconds')
    RATE_LIMIT_MAX: int = Field(default=20, description='Max requests per window')

    # ========================================
    # Redis (optional — falls back to in-memory cache)
    # ========================================
    REDIS_URL: str = Field(
        default='',
        description='Redis URL (empty = use in-memory cache). Example: redis://localhost:6379/0'
    )
    REDIS_ENABLED: bool = Field(default=False, description='Enable Redis caching')
    CACHE_TTL_SETTINGS: int = Field(default=300, description='Cache TTL for settings (seconds)')
    CACHE_TTL_PERMISSIONS: int = Field(default=60, description='Cache TTL for permissions (seconds)')
    CACHE_TTL_USER: int = Field(default=120, description='Cache TTL for user data (seconds)')

    # ========================================
    # Database Pool Tuning
    # ========================================
    DB_POOL_SIZE: int = Field(default=5, description='Database connection pool size')
    DB_MAX_OVERFLOW: int = Field(default=10, description='Max overflow connections')
    DB_POOL_TIMEOUT: int = Field(default=30, description='Pool timeout in seconds')
    DB_STATEMENT_TIMEOUT: int = Field(default=10000, description='Statement timeout in ms')

    # ========================================
    # Performance
    # ========================================
    GC_INTERVAL_SECONDS: int = Field(default=300, description='Garbage collection interval')
    CACHE_CLEANUP_INTERVAL: int = Field(default=600, description='Cache cleanup interval')
    PERFORMANCE_MONITOR_INTERVAL: int = Field(default=60, description='Perf monitor interval')

    # ========================================
    # Webhook (optional)
    # ========================================
    WEBHOOK_URL: str = Field(default='', description='Webhook URL (empty = polling)')
    WEBHOOK_PORT: int = Field(default=8443, description='Webhook port')

    # ========================================
    # Health Check
    # ========================================
    HEALTH_CHECK_PORT: int = Field(default=8080, description='Health check HTTP server port')

    # ========================================
    # Auto Restart
    # ========================================
    AUTO_RESTART: bool = Field(default=True, description='Auto-restart on crash')
    MAX_RESTART_ATTEMPTS: int = Field(default=5, description='Max restart attempts')
    RESTART_DELAY_SECONDS: int = Field(default=10, description='Delay between restarts')

    # ========================================
    # Derived Properties
    # ========================================
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == 'production'

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == 'development'

    @property
    def use_webhook(self) -> bool:
        return bool(self.WEBHOOK_URL)

    # ========================================
    # Validators
    # ========================================
    @field_validator('BOT_TOKEN')
    @classmethod
    def validate_bot_token(cls, v: str) -> str:
        if ':' not in v:
            raise ValueError('BOT_TOKEN must be in format "123456789:AA..."')
        return v

    @field_validator('DATABASE_URL')
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v.startswith('postgresql+asyncpg://'):
            raise ValueError(
                'DATABASE_URL must use postgresql+asyncpg:// scheme '
                '(e.g. postgresql+asyncpg://user:pass@host:5432/db)'
            )
        return v


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance. Loads from .env on first call."""
    return Settings()


# Convenience export
settings = get_settings()
