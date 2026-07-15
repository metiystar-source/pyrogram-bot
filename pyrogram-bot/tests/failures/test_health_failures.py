"""
test_health_failures.py

Tests for health check server failure scenarios.

Tests:
- Database connection failure
- Redis connection failure
- Bot not ready
- Server startup/shutdown edge cases
- Endpoint response codes
"""

import asyncio
import aiohttp
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.health.health_server import HealthServer


@pytest.fixture
async def health_server():
    """Create and start a HealthServer on a test port."""
    server = HealthServer(port=18090, host='127.0.0.1')
    await server.start()
    yield server
    await server.stop()


class TestHealthServerFailures:

    @pytest.mark.asyncio
    async def test_start_when_already_running(self):
        """Starting twice should be safe."""
        server = HealthServer(port=18091, host='127.0.0.1')
        await server.start()
        await server.start()  # Should not raise
        await server.stop()

    @pytest.mark.asyncio
    async def test_stop_without_start(self):
        """Stopping without starting should be safe."""
        server = HealthServer(port=18092, host='127.0.0.1')
        await server.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_double_stop(self):
        server = HealthServer(port=18093, host='127.0.0.1')
        await server.start()
        await server.stop()
        await server.stop()  # Should not raise


class TestHealthCheckEndpoints:

    @pytest.mark.asyncio
    async def test_root_endpoint(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18090/') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert data['service'] == 'pyrogram-bot'

    @pytest.mark.asyncio
    async def test_health_endpoint_always_200(self, health_server):
        """The /health endpoint should always return 200 (liveness)."""
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18090/health') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert data['status'] == 'healthy'

    @pytest.mark.asyncio
    async def test_ready_endpoint_503_when_not_ready(self, health_server):
        """When bot is not ready, /health/ready should return 503."""
        health_server.mark_bot_not_ready()

        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18090/health/ready') as resp:
                assert resp.status == 503
                data = await resp.json()
                assert data['status'] == 'unhealthy'
                assert data['checks']['bot']['ready'] is False

    @pytest.mark.asyncio
    async def test_stats_endpoint(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18090/health/stats') as resp:
                assert resp.status == 200
                data = await resp.json()
                assert 'uptime_seconds' in data
                assert 'pid' in data

    @pytest.mark.asyncio
    async def test_nonexistent_endpoint_returns_404(self, health_server):
        async with aiohttp.ClientSession() as session:
            async with session.get('http://127.0.0.1:18090/nonexistent') as resp:
                assert resp.status == 404


class TestHealthCheckDatabaseFailure:

    @pytest.mark.asyncio
    async def test_ready_endpoint_db_failure(self, health_server):
        """When database is down, /health/ready should report unhealthy."""
        health_server.mark_bot_ready()

        # Mock database check to fail
        with patch.object(health_server, '_check_database', new_callable=AsyncMock) as mock_db:
            mock_db.return_value = False

            async with aiohttp.ClientSession() as session:
                async with session.get('http://127.0.0.1:18090/health/ready') as resp:
                    assert resp.status == 503
                    data = await resp.json()
                    assert data['checks']['database']['connected'] is False

    @pytest.mark.asyncio
    async def test_ready_endpoint_db_success(self, health_server):
        """When database is up, /health/ready should report healthy (if bot ready)."""
        health_server.mark_bot_ready()

        with patch.object(health_server, '_check_database', new_callable=AsyncMock) as mock_db:
            mock_db.return_value = True

            async with aiohttp.ClientSession() as session:
                async with session.get('http://127.0.0.1:18090/health/ready') as resp:
                    data = await resp.json()
                    assert data['checks']['database']['connected'] is True


class TestHealthCheckRedisFailure:

    @pytest.mark.asyncio
    async def test_ready_endpoint_redis_failure(self, health_server):
        """When Redis is down, /health/ready should report unhealthy."""
        health_server.mark_bot_ready()

        with patch.object(health_server, '_check_database', new_callable=AsyncMock) as mock_db:
            mock_db.return_value = True

            with patch('bot.core.config.settings.REDIS_ENABLED', True):
                with patch.object(health_server, '_check_redis', new_callable=AsyncMock) as mock_redis:
                    mock_redis.return_value = False

                    async with aiohttp.ClientSession() as session:
                        async with session.get('http://127.0.0.1:18090/health/ready') as resp:
                            assert resp.status == 503
                            data = await resp.json()
                            assert data['checks']['redis']['connected'] is False


class TestHealthServerHelpers:

    def test_uptime_zero_before_start(self):
        server = HealthServer(port=18094)
        assert server._get_uptime() == 0

    def test_format_uptime(self):
        import time
        server = HealthServer(port=18095)
        server._started_at = time.time() - 30
        result = server._format_uptime()
        assert 's' in result

    @pytest.mark.asyncio
    async def test_mark_ready_and_not_ready(self):
        server = HealthServer(port=18096, host='127.0.0.1')
        await server.start()

        assert server._bot_ready is False

        server.mark_bot_ready()
        assert server._bot_ready is True

        server.mark_bot_not_ready()
        assert server._bot_ready is False

        await server.stop()

    @pytest.mark.asyncio
    async def test_check_database_failure(self):
        """_check_database should return False on exception."""
        server = HealthServer(port=18097)

        with patch('bot.core.database.engine') as mock_engine:
            mock_engine.connect.side_effect = Exception('Connection refused')
            result = await server._check_database()
            assert result is False

    @pytest.mark.asyncio
    async def test_check_redis_in_memory_mode(self):
        """In-memory cache mode should always return True."""
        server = HealthServer(port=18098)

        with patch('bot.core.redis_client.get_redis_client') as mock_get:
            mock_client = MagicMock()
            mock_client.is_using_redis = False
            mock_get.return_value = mock_client

            result = await server._check_redis()
            assert result is True
