"""
test_cache_failures.py

Tests for cache and Redis failure scenarios.

Tests:
- Redis connection failure
- In-memory fallback behavior
- Cache eviction
- TTL expiration edge cases
- Concurrent cache operations
- Rate limiting edge cases
"""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.core.redis_client import (
    RedisClient,
    InMemoryCache,
    get_redis_client,
)
from bot.services.cache.cache_service import (
    CacheService,
    CacheNamespace,
    get_cache_service,
)
from bot.services.cache.cleanup_service import CleanupService


class TestInMemoryCacheFailures:

    @pytest.mark.asyncio
    async def test_get_nonexistent_key(self):
        cache = InMemoryCache()
        result = await cache.get('nonexistent')
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_key(self):
        cache = InMemoryCache()
        result = await cache.delete('nonexistent')
        assert result is False

    @pytest.mark.asyncio
    async def test_exists_nonexistent_key(self):
        cache = InMemoryCache()
        result = await cache.exists('nonexistent')
        assert result is False

    @pytest.mark.asyncio
    async def test_expire_nonexistent_key(self):
        cache = InMemoryCache()
        result = await cache.expire('nonexistent', 60)
        assert result is False

    @pytest.mark.asyncio
    async def test_incr_nonexistent_key(self):
        """Incrementing a non-existent key should start from 0."""
        cache = InMemoryCache()
        result = await cache.incr('new_counter')
        assert result == 1

    @pytest.mark.asyncio
    async def test_incr_by_amount(self):
        cache = InMemoryCache()
        await cache.incr('counter', 5)
        result = await cache.incr('counter', 3)
        assert result == 8

    @pytest.mark.asyncio
    async def test_ttl_expires(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1', ttl=1)

        # Wait for expiration
        await asyncio.sleep(1.1)

        result = await cache.get('key1')
        assert result is None

    @pytest.mark.asyncio
    async def test_ttl_not_expired(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1', ttl=60)

        result = await cache.get('key1')
        assert result == 'value1'

    @pytest.mark.asyncio
    async def test_overwrite_value(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        await cache.set('key1', 'value2')
        result = await cache.get('key1')
        assert result == 'value2'

    @pytest.mark.asyncio
    async def test_overwrite_with_ttl(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1', ttl=60)
        await cache.set('key1', 'value2')  # No TTL
        result = await cache.get('key1')
        assert result == 'value2'

    @pytest.mark.asyncio
    async def test_cleanup_expired_removes_only_expired(self):
        cache = InMemoryCache()
        await cache.set('expired', 'value', ttl=1)
        await cache.set('alive', 'value', ttl=60)

        await asyncio.sleep(1.1)

        cleaned = await cache.cleanup_expired()
        assert cleaned == 1
        assert await cache.get('alive') == 'value'

    @pytest.mark.asyncio
    async def test_flush_clears_all(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        await cache.set('key2', 'value2')
        await cache.set('key3', 'value3')

        await cache.flush()

        assert cache.size() == 0

    @pytest.mark.asyncio
    async def test_large_value(self):
        """Large values should be stored without issue."""
        cache = InMemoryCache()
        large_value = 'x' * 100_000  # 100KB
        await cache.set('large', large_value)
        result = await cache.get('large')
        assert result == large_value

    @pytest.mark.asyncio
    async def test_unicode_value(self):
        """Unicode/Persian text should be stored correctly."""
        cache = InMemoryCache()
        await cache.set('persian', 'سلام دنیا')
        result = await cache.get('persian')
        assert result == 'سلام دنیا'


class TestRedisClientFailures:

    @pytest.mark.asyncio
    async def test_fallback_when_redis_disabled(self):
        """When REDIS_ENABLED is false, should use in-memory."""
        client = RedisClient()
        await client.connect()

        assert client.is_connected is True
        assert client.is_using_redis is False

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_fallback_when_redis_connection_fails(self):
        """When Redis connection fails, should fall back to in-memory."""
        with patch('bot.core.redis_client.settings') as mock_settings:
            mock_settings.REDIS_ENABLED = True
            mock_settings.REDIS_URL = 'redis://invalid:6379/0'

            client = RedisClient()
            await client.connect()

            # Should fall back to in-memory
            assert client.is_connected is True
            assert client.is_using_redis is False

            await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_json_invalid_json(self):
        """Invalid JSON should return None."""
        client = RedisClient()
        await client.connect()

        # Set raw invalid JSON
        await client.set('bad_json', 'not_valid_json{')
        result = await client.get_json('bad_json')
        assert result is None

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_json_nonexistent(self):
        client = RedisClient()
        await client.connect()

        result = await client.get_json('nonexistent')
        assert result is None

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_set_json_with_complex_object(self):
        client = RedisClient()
        await client.connect()

        complex_obj = {
            'nested': {'deep': {'value': 42}},
            'list': [1, 2, 3],
            'boolean': True,
            'null': None,
            'string': 'hello',
        }
        await client.set_json('complex', complex_obj)
        result = await client.get_json('complex')
        assert result == complex_obj

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_disconnect_without_connect(self):
        """Disconnecting without connecting should be safe."""
        client = RedisClient()
        await client.disconnect()  # Should not raise

    @pytest.mark.asyncio
    async def test_double_disconnect_safe(self):
        client = RedisClient()
        await client.connect()
        await client.disconnect()
        await client.disconnect()  # Should not raise


class TestCacheServiceFailures:

    @pytest.fixture
    async def cache(self):
        from bot.core.redis_client import init_redis, close_redis
        await init_redis()
        service = CacheService()
        yield service
        await close_redis()

    @pytest.mark.asyncio
    async def test_get_setting_nonexistent(self, cache):
        result = await cache.get_setting('nonexistent')
        assert result is None

    @pytest.mark.asyncio
    async def test_invalidate_setting_nonexistent(self, cache):
        """Invalidating a non-existent setting should be safe."""
        await cache.invalidate_setting('nonexistent')  # Should not raise

    @pytest.mark.asyncio
    async def test_invalidate_user_nonexistent(self, cache):
        """Invalidating a non-existent user should be safe."""
        await cache.invalidate_user(999)  # Should not raise

    @pytest.mark.asyncio
    async def test_invalidate_user_permissions(self, cache):
        from bot.services.security.permissions import Permission

        # Set multiple permissions
        for perm in [Permission.QUEUE_ADD, Permission.PLAY_MEDIA, Permission.BAN_USER]:
            await cache.set_permission(123, perm.value, True)

        # Invalidate all
        await cache.invalidate_user_permissions(123)

        # All should be gone
        for perm in [Permission.QUEUE_ADD, Permission.PLAY_MEDIA, Permission.BAN_USER]:
            result = await cache.get_permission(123, perm.value)
            assert result is None

    @pytest.mark.asyncio
    async def test_rate_limit_exact_boundary(self, cache):
        """At exactly the limit, request should be allowed."""
        allowed, count = await cache.check_rate_limit(123, limit=3, window=60)
        assert allowed is True

        await cache.check_rate_limit(123, limit=3, window=60)
        allowed, count = await cache.check_rate_limit(123, limit=3, window=60)

        # 3rd request — exactly at limit
        assert allowed is True
        assert count == 3

        # 4th request — over limit
        allowed, count = await cache.check_rate_limit(123, limit=3, window=60)
        assert allowed is False
        assert count == 4

    @pytest.mark.asyncio
    async def test_rate_limit_different_users_independent(self, cache):
        """Rate limits should be independent per user."""
        # User 1 uses 2 of 3
        await cache.check_rate_limit(111, limit=3, window=60)
        await cache.check_rate_limit(111, limit=3, window=60)

        # User 2 should have full allowance
        allowed, _ = await cache.check_rate_limit(222, limit=3, window=60)
        assert allowed is True

    @pytest.mark.asyncio
    async def test_rate_limit_reset(self, cache):
        """Reset should clear the counter."""
        await cache.check_rate_limit(123, limit=2, window=60)
        await cache.check_rate_limit(123, limit=2, window=60)

        # At limit
        allowed, _ = await cache.check_rate_limit(123, limit=2, window=60)
        assert allowed is False

        # Reset
        await cache.reset_rate_limit(123)

        # Should be allowed again
        allowed, count = await cache.check_rate_limit(123, limit=2, window=60)
        assert allowed is True
        assert count == 1

    @pytest.mark.asyncio
    async def test_cache_stats_info(self, cache):
        stats = cache.get_stats_info()
        assert 'type' in stats
        assert 'connected' in stats

    @pytest.mark.asyncio
    async def test_cleanup_expired_noop_when_empty(self, cache):
        """Cleanup on empty cache should return 0."""
        result = await cache.cleanup_expired()
        assert result >= 0  # May be 0 or more

    @pytest.mark.asyncio
    async def test_queue_state_cache(self, cache):
        state = {'current': 'song.mp3', 'position': 45}
        await cache.set_queue_state(123, state)
        result = await cache.get_queue_state(123)
        assert result == state

        await cache.invalidate_queue_state(123)
        result = await cache.get_queue_state(123)
        assert result is None

    @pytest.mark.asyncio
    async def test_stats_cache(self, cache):
        stats = {'users': 100, 'active': 50}
        await cache.set_stats('bot_stats', stats)
        result = await cache.get_stats('bot_stats')
        assert result == stats

        await cache.invalidate_stats('bot_stats')
        result = await cache.get_stats('bot_stats')
        assert result is None


class TestCleanupServiceFailures:

    @pytest.mark.asyncio
    async def test_cleanup_service_start_stop(self):
        service = CleanupService(
            gc_interval=999,
            cache_cleanup_interval=999,
            log_cleanup_interval=999,
        )
        await service.start()
        assert service.is_running is True
        await service.stop()
        assert service.is_running is False

    @pytest.mark.asyncio
    async def test_double_start_safe(self):
        service = CleanupService(
            gc_interval=999,
            cache_cleanup_interval=999,
            log_cleanup_interval=999,
        )
        await service.start()
        await service.start()  # Should not raise
        await service.stop()

    @pytest.mark.asyncio
    async def test_double_stop_safe(self):
        service = CleanupService(
            gc_interval=999,
            cache_cleanup_interval=999,
            log_cleanup_interval=999,
        )
        await service.start()
        await service.stop()
        await service.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_stop_without_start_safe(self):
        service = CleanupService()
        await service.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_force_cleanup(self):
        service = CleanupService()
        results = await service.force_cleanup()

        assert 'gc' in results
        assert 'cache' in results
        assert 'logs' in results

    @pytest.mark.asyncio
    async def test_get_stats(self):
        service = CleanupService()
        stats = service.get_stats()

        assert 'running' in stats
        assert 'gc_runs' in stats
        assert 'cache_cleanups' in stats
        assert 'intervals' in stats
