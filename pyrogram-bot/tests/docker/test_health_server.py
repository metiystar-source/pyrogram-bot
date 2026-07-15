"""
test_health_server.py

Tests for the Health Check HTTP server.

Tests the health check endpoints without requiring
a real database or Redis connection.
"""

import asyncio
import aiohttp
import pytest

from bot.health.health_server import HealthServer


@pytest.fixture
async def health_server():
    """Create and start a HealthServer on a test port."""
    server = HealthServer(port=18080, host='127.0.0.1')
    await server.start()
    yield server
    await server.stop()


class TestHealthServerLifecycle:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        server = HealthServer(port=18081, host='127.0.0.1')
        assert server.is_running is False

        await server.start()
        assert server.is_running is True

        await server.stop()
        assert server.is_running is False

    @pytest.mark.asyncio
    async def test_double_start_is_safe(self):
        server = HealthServer(port=18082, host='127.0.0.1')
        await server.start()
        await server.start()  # Should not raise
        await server.stop()

    @pytest.mark.asyncio
    async def test_stop_without_start_is_safe(self):
        server = HealthServer(port=18083, host='127.0.0.1')
        await server.stop()  # Should not raise


class TestHealthEndpoints:

    @pytest.mark.asyncio
    async def test_root_endpoint(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18080/') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert data['service'] == 'pyrogram-bot'
                assert data['status'] == 'running'
                assert 'endpoints' in data

    @pytest.mark.asyncio
    async def test_health_endpoint(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18080/health') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert data['status'] == 'healthy'
                assert 'timestamp' in data
                assert 'uptime_seconds' in data
                assert data['uptime_seconds'] >= 0

    @pytest.mark.asyncio
    async def test_ready_endpoint_not_ready(self, health_server):
        """Bot is not marked as ready, so /health/ready should return 503."""
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18080/health/ready') as resp:
                assert resp.status == 503  # Not ready
                data = await resp.json()
                assert data['status'] == 'unhealthy'
                assert 'checks' in data
                assert data['checks']['bot']['ready'] is False

    @pytest.mark.asyncio
    async def test_ready_endpoint_after_mark_ready(self, health_server):
        """After mark_bot_ready(), the bot check should pass."""
        health_server.mark_bot_ready()

        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18080/health/ready') as resp:
                # May still be 503 if DB is not connected, but bot check should pass
                data = await resp.json()
                assert data['checks']['bot']['ready'] is True
                assert data['checks']['bot']['status'] == 'healthy'

    @pytest.mark.asyncio
    async def test_stats_endpoint(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18080/health/stats') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert 'uptime_seconds' in data
                assert 'uptime_formatted' in data
                assert 'bot_ready' in data
                assert 'pid' in data
                assert 'timestamp' in data


class TestHealthServerHelpers:

    def test_get_uptime(self):
        server = HealthServer(port=18084)
        assert server._get_uptime() == 0  # Not started

    def test_format_uptime_seconds(self):
        import time
        server = HealthServer(port=18085)
        # Set started_at to 30 seconds ago
        server._started_at = time.time() - 30
        result = server._format_uptime()
        assert 's' in result

    @pytest.mark.asyncio
    async def test_mark_bot_ready(self):
        server = HealthServer(port=18086, host='127.0.0.1')
        await server.start()

        assert server._bot_ready is False
        server.mark_bot_ready()
        assert server._bot_ready is True

        server.mark_bot_not_ready()
        assert server._bot_ready is False

        await server.stop()


class TestHealthServerSingleton:

    def test_get_health_server_returns_instance(self):
        from bot.health.health_server import get_health_server
        server = get_health_server()
        assert server is not None
        assert isinstance(server, HealthServer)
