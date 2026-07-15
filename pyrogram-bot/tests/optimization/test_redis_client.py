"""
test_redis_client.py

Tests for RedisClient and InMemoryCache.

These tests don't require a real Redis server — they test
the in-memory fallback and the abstraction layer.
"""

import asyncio
import pytest

from bot.core.redis_client import (
    RedisClient,
    InMemoryCache,
    get_redis_client,
    init_redis,
    close_redis,
)


class TestInMemoryCache:

    @pytest.mark.asyncio
    async def test_set_and_get(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        result = await cache.get('key1')
        assert result == 'value1'

    @pytest.mark.asyncio
    async def test_get_nonexistent(self):
        cache = InMemoryCache()
        result = await cache.get('nonexistent')
        assert result is None

    @pytest.mark.asyncio
    async def test_delete(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        deleted = await cache.delete('key1')
        assert deleted is True
        assert await cache.get('key1') is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent(self):
        cache = InMemoryCache()
        deleted = await cache.delete('nonexistent')
        assert deleted is False

    @pytest.mark.asyncio
    async def test_exists(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        assert await cache.exists('key1') is True
        assert await cache.exists('key2') is False

    @pytest.mark.asyncio
    async def test_ttl_expiration(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1', ttl=0)  # 0 seconds = immediate expiry

        # Wait a tiny bit
        await asyncio.sleep(0.01)

        result = await cache.get('key1')
        assert result is None

    @pytest.mark.asyncio
    async def test_ttl_not_expired(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1', ttl=60)
        result = await cache.get('key1')
        assert result == 'value1'

    @pytest.mark.asyncio
    async def test_incr(self):
        cache = InMemoryCache()
        count = await cache.incr('counter')
        assert count == 1
        count = await cache.incr('counter')
        assert count == 2
        count = await cache.incr('counter', 5)
        assert count == 7

    @pytest.mark.asyncio
    async def test_expire(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        result = await cache.expire('key1', 60)
        assert result is True

    @pytest.mark.asyncio
    async def test_expire_nonexistent(self):
        cache = InMemoryCache()
        result = await cache.expire('nonexistent', 60)
        assert result is False

    @pytest.mark.asyncio
    async def test_cleanup_expired(self):
        cache = InMemoryCache()
        # Set some keys with very short TTL
        await cache.set('key1', 'value1', ttl=0)
        await cache.set('key2', 'value2', ttl=0)
        await cache.set('key3', 'value3', ttl=60)  # Not expired

        await asyncio.sleep(0.01)  # Wait for expiry

        cleaned = await cache.cleanup_expired()
        assert cleaned == 2
        assert cache.size() == 1

    @pytest.mark.asyncio
    async def test_flush(self):
        cache = InMemoryCache()
        await cache.set('key1', 'value1')
        await cache.set('key2', 'value2')
        await cache.flush()
        assert cache.size() == 0

    def test_size(self):
        cache = InMemoryCache()
        assert cache.size() == 0


class TestRedisClient:

    @pytest.mark.asyncio
    async def test_connect_without_redis(self):
        """When REDIS_ENABLED is false, should use in-memory fallback."""
        client = RedisClient()
        await client.connect()

        assert client.is_connected is True
        assert client.is_using_redis is False

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_set_fallback(self):
        client = RedisClient()
        await client.connect()

        await client.set('key1', 'value1')
        result = await client.get('key1')
        assert result == 'value1'

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_delete_fallback(self):
        client = RedisClient()
        await client.connect()

        await client.set('key1', 'value1')
        deleted = await client.delete('key1')
        assert deleted is True

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_json_fallback(self):
        client = RedisClient()
        await client.connect()

        await client.set_json('key1', {'name': 'test', 'value': 42})
        result = await client.get_json('key1')
        assert result == {'name': 'test', 'value': 42}

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_json_nonexistent(self):
        client = RedisClient()
        await client.connect()

        result = await client.get_json('nonexistent')
        assert result is None

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_set_json_with_ttl(self):
        client = RedisClient()
        await client.connect()

        await client.set_json('key1', {'data': 'test'}, ttl=0)

        await asyncio.sleep(0.01)

        result = await client.get_json('key1')
        assert result is None

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_exists_fallback(self):
        client = RedisClient()
        await client.connect()

        await client.set('key1', 'value1')
        assert await client.exists('key1') is True
        assert await client.exists('key2') is False

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_incr_fallback(self):
        client = RedisClient()
        await client.connect()

        count = await client.incr('counter')
        assert count == 1
        count = await client.incr('counter')
        assert count == 2

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_cleanup_expired_fallback(self):
        client = RedisClient()
        await client.connect()

        await client.set('key1', 'value1', ttl=0)
        await asyncio.sleep(0.01)

        cleaned = await client.cleanup_expired()
        assert cleaned == 1

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_get_stats_in_memory(self):
        client = RedisClient()
        await client.connect()

        await client.set('key1', 'value1')
        stats = client.get_stats()

        assert stats['type'] == 'in_memory'
        assert stats['connected'] is True
        assert stats['size'] == 1

        await client.disconnect()


class TestRedisClientSingleton:

    @pytest.mark.asyncio
    async def test_get_redis_client_singleton(self):
        client1 = get_redis_client()
        client2 = get_redis_client()
        assert client1 is client2

    @pytest.mark.asyncio
    async def test_init_and_close_redis(self):
        await init_redis()
        client = get_redis_client()
        assert client.is_connected is True

        await close_redis()

        # After close, a new client should be created on next get
        # (the singleton is cleared)
