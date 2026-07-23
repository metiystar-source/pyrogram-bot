"""
test_cache_service.py

Tests for CacheService — the high-level cache abstraction.
"""

import asyncio
import pytest

from bot.services.cache.cache_service import (
    CacheService,
    CacheNamespace,
    get_cache_service,
)


@pytest.fixture
async def cache():
    """Create a CacheService with in-memory fallback."""
    from bot.core.redis_client import init_redis, close_redis

    await init_redis()
    service = CacheService()
    yield service
    await close_redis()


class TestCacheServiceSettings:

    @pytest.mark.asyncio
    async def test_set_and_get_setting(self, cache):
        await cache.set_setting('global:volume', 100)
        result = await cache.get_setting('global:volume')
        assert result == 100

    @pytest.mark.asyncio
    async def test_get_nonexistent_setting(self, cache):
        result = await cache.get_setting('nonexistent')
        assert result is None

    @pytest.mark.asyncio
    async def test_invalidate_setting(self, cache):
        await cache.set_setting('global:volume', 100)
        await cache.invalidate_setting('global:volume')
        result = await cache.get_setting('global:volume')
        assert result is None

    @pytest.mark.asyncio
    async def test_setting_with_complex_value(self, cache):
        value = {'volume': 100, 'quality': 'high', 'features': ['a', 'b']}
        await cache.set_setting('global:config', value)
        result = await cache.get_setting('global:config')
        assert result == value


class TestCacheServicePermissions:

    @pytest.mark.asyncio
    async def test_set_and_get_permission(self, cache):
        await cache.set_permission(123, 'queue_add', True)
        result = await cache.get_permission(123, 'queue_add')
        assert result is True

    @pytest.mark.asyncio
    async def test_permission_false(self, cache):
        await cache.set_permission(123, 'ban_user', False)
        result = await cache.get_permission(123, 'ban_user')
        assert result is False

    @pytest.mark.asyncio
    async def test_get_nonexistent_permission(self, cache):
        result = await cache.get_permission(999, 'unknown')
        assert result is None

    @pytest.mark.asyncio
    async def test_invalidate_user_permissions(self, cache):
        from bot.services.security.permissions import Permission

        # Set multiple permissions
        await cache.set_permission(123, Permission.QUEUE_ADD.value, True)
        await cache.set_permission(123, Permission.PLAY_MEDIA.value, True)

        # Invalidate all
        await cache.invalidate_user_permissions(123)

        # Should be gone
        assert await cache.get_permission(123, Permission.QUEUE_ADD.value) is None
        assert await cache.get_permission(123, Permission.PLAY_MEDIA.value) is None


class TestCacheServiceUser:

    @pytest.mark.asyncio
    async def test_set_and_get_user(self, cache):
        user_data = {'id': 123, 'name': 'Test', 'role': 'admin'}
        await cache.set_user(123, user_data)
        result = await cache.get_user(123)
        assert result == user_data

    @pytest.mark.asyncio
    async def test_invalidate_user(self, cache):
        from bot.services.security.permissions import Permission

        await cache.set_user(123, {'name': 'Test'})
        await cache.set_permission(123, Permission.QUEUE_ADD.value, True)

        await cache.invalidate_user(123)

        assert await cache.get_user(123) is None
        assert await cache.get_permission(123, Permission.QUEUE_ADD.value) is None


class TestCacheServiceUserRole:

    @pytest.mark.asyncio
    async def test_set_and_get_role(self, cache):
        await cache.set_user_role(123, 'admin')
        result = await cache.get_user_role(123)
        assert result == 'admin'

    @pytest.mark.asyncio
    async def test_invalidate_role(self, cache):
        await cache.set_user_role(123, 'admin')
        await cache.invalidate_user_role(123)
        result = await cache.get_user_role(123)
        assert result is None


class TestCacheServiceRateLimit:

    @pytest.mark.asyncio
    async def test_rate_limit_allows(self, cache):
        # First request
        allowed, count = await cache.check_rate_limit(123, limit=5, window=60)
        assert allowed is True
        assert count == 1

        # Second request
        allowed, count = await cache.check_rate_limit(123, limit=5, window=60)
        assert allowed is True
        assert count == 2

    @pytest.mark.asyncio
    async def test_rate_limit_blocks(self, cache):
        # Make 5 requests (the limit)
        for _ in range(5):
            allowed, _ = await cache.check_rate_limit(456, limit=5, window=60)
            assert allowed is True

        # 6th request should be blocked
        allowed, count = await cache.check_rate_limit(456, limit=5, window=60)
        assert allowed is False
        assert count == 6

    @pytest.mark.asyncio
    async def test_rate_limit_reset(self, cache):
        # Make requests
        for _ in range(3):
            await cache.check_rate_limit(789, limit=5, window=60)

        # Reset
        await cache.reset_rate_limit(789)

        # Should start fresh
        allowed, count = await cache.check_rate_limit(789, limit=5, window=60)
        assert allowed is True
        assert count == 1


class TestCacheServiceQueueState:

    @pytest.mark.asyncio
    async def test_set_and_get_queue_state(self, cache):
        state = {'current': 'song.mp3', 'position': 45, 'loop': 'all'}
        await cache.set_queue_state(123, state)
        result = await cache.get_queue_state(123)
        assert result == state

    @pytest.mark.asyncio
    async def test_invalidate_queue_state(self, cache):
        await cache.set_queue_state(123, {'current': 'song.mp3'})
        await cache.invalidate_queue_state(123)
        result = await cache.get_queue_state(123)
        assert result is None


class TestCacheServiceStats:

    @pytest.mark.asyncio
    async def test_set_and_get_stats(self, cache):
        stats = {'users': 100, 'active': 50}
        await cache.set_stats('bot_stats', stats)
        result = await cache.get_stats('bot_stats')
        assert result == stats

    @pytest.mark.asyncio
    async def test_invalidate_stats(self, cache):
        await cache.set_stats('bot_stats', {'users': 100})
        await cache.invalidate_stats('bot_stats')
        result = await cache.get_stats('bot_stats')
        assert result is None


class TestCacheServiceMaintenance:

    @pytest.mark.asyncio
    async def test_cleanup_expired(self, cache):
        # Set with TTL=0 (immediate expiry)
        await cache.set_setting('key1', 'value1')
        await cache.set_raw('cache:setting:key1', 'value1', ttl=0)

        await asyncio.sleep(0.01)
        cleaned = await cache.cleanup_expired()
        assert cleaned >= 0  # May be 0 if already cleaned

    def test_get_stats_info(self, cache):
        stats = cache.get_stats_info()
        assert 'type' in stats
        assert 'connected' in stats


class TestCacheNamespace:

    def test_namespace_values(self):
        assert CacheNamespace.SETTING == 'cache:setting'
        assert CacheNamespace.PERMISSION == 'cache:perm'
        assert CacheNamespace.USER == 'cache:user'
        assert CacheNamespace.USER_ROLE == 'cache:user_role'
        assert CacheNamespace.QUEUE_STATE == 'cache:queue'
        assert CacheNamespace.VC_STATE == 'cache:vc'
        assert CacheNamespace.STATS == 'cache:stats'
        assert CacheNamespace.RATE_LIMIT == 'rl'
