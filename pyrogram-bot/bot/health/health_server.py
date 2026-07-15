"""
health_server.py

Lightweight HTTP server for health checks.

Provides endpoints for:
- /health        → shallow check (process is alive)
- /health/ready  → deep check (DB + Redis connectivity)
- /health/stats  → basic stats (uptime, memory)

This server runs on a separate port (default 8080) and is used by:
- Docker HEALTHCHECK
- Railway health check
- Kubernetes liveness/readiness probes
- Load balancers

SOLID:
- Single Responsibility: only reports health status
"""

import asyncio
import json
import os
import time
from datetime import datetime, timedelta
from typing import Optional

from aiohttp import web

from bot.core.logger import logger
from bot.utils.time_utils import utcnow


class HealthServer:
    """
    Lightweight HTTP health check server.

    Runs independently from the Pyrogram bot, so even if the bot
    is stuck, the health check can still respond (or fail, which
    triggers a restart).
    """

    def __init__(self, port: int = 8080, host: str = '0.0.0.0') -> None:
        self._port = port
        self._host = host
        self._app: Optional[web.Application] = None
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._started_at: Optional[float] = None
        self._bot_ready = False  # Set to True when bot fully starts

    @property
    def is_running(self) -> bool:
        return self._runner is not None and self._site is not None

    def mark_bot_ready(self) -> None:
        """Mark the bot as fully ready (call after all services start)."""
        self._bot_ready = True
        logger.info('Health server: bot marked as ready')

    def mark_bot_not_ready(self) -> None:
        """Mark the bot as not ready (call during shutdown)."""
        self._bot_ready = False

    async def start(self) -> None:
        """Start the health check HTTP server."""
        if self.is_running:
            return

        self._started_at = time.time()

        self._app = web.Application()
        self._app.router.add_get('/health', self._handle_health)
        self._app.router.add_get('/health/ready', self._handle_ready)
        self._app.router.add_get('/health/stats', self._handle_stats)
        self._app.router.add_get('/', self._handle_root)

        self._runner = web.AppRunner(self._app)
        await self._runner.setup()

        self._site = web.TCPSite(self._runner, self._host, self._port)
        await self._site.start()

        logger.info(f'Health check server started on http://{self._host}:{self._port}')

    async def stop(self) -> None:
        """Stop the health check server."""
        self._bot_ready = False

        if self._site:
            await self._site.stop()
            self._site = None

        if self._runner:
            await self._runner.cleanup()
            self._runner = None

        logger.info('Health check server stopped')

    # ========================================
    # Handlers
    # ========================================

    async def _handle_root(self, request: web.Request) -> web.Response:
        """Root endpoint — basic info."""
        return web.json_response({
            'service': 'pyrogram-bot',
            'status': 'running',
            'endpoints': ['/health', '/health/ready', '/health/stats'],
        })

    async def _handle_health(self, request: web.Request) -> web.Response:
        """
        Shallow health check (liveness probe).

        Returns 200 if the process is alive and the event loop is running.
        Does NOT check external dependencies.
        """
        return web.json_response({
            'status': 'healthy',
            'timestamp': utcnow().isoformat() + 'Z',
            'uptime_seconds': self._get_uptime(),
        })

    async def _handle_ready(self, request: web.Request) -> web.Response:
        """
        Deep readiness check (readiness probe).

        Checks:
        - Bot is fully started
        - Database is accessible
        - Redis is accessible (if enabled)

        Returns 200 if all checks pass, 503 otherwise.
        """
        checks: dict[str, dict] = {}
        all_healthy = True

        # Check bot readiness
        checks['bot'] = {
            'status': 'healthy' if self._bot_ready else 'not_ready',
            'ready': self._bot_ready,
        }
        if not self._bot_ready:
            all_healthy = False

        # Check database
        db_ok = await self._check_database()
        checks['database'] = {
            'status': 'healthy' if db_ok else 'unhealthy',
            'connected': db_ok,
        }
        if not db_ok:
            all_healthy = False

        # Check Redis (if enabled)
        from bot.core.config import settings
        if settings.REDIS_ENABLED:
            redis_ok = await self._check_redis()
            checks['redis'] = {
                'status': 'healthy' if redis_ok else 'unhealthy',
                'connected': redis_ok,
            }
            if not redis_ok:
                all_healthy = False

        status_code = 200 if all_healthy else 503
        return web.json_response(
            {
                'status': 'healthy' if all_healthy else 'unhealthy',
                'timestamp': utcnow().isoformat() + 'Z',
                'checks': checks,
            },
            status=status_code,
        )

    async def _handle_stats(self, request: web.Request) -> web.Response:
        """Basic stats endpoint."""
        stats: dict = {
            'uptime_seconds': self._get_uptime(),
            'uptime_formatted': self._format_uptime(),
            'bot_ready': self._bot_ready,
            'pid': os.getpid(),
            'timestamp': utcnow().isoformat() + 'Z',
        }

        # Add performance stats if available
        try:
            from bot.services.cache.performance_monitor import get_performance_monitor
            monitor = get_performance_monitor()
            perf_stats = monitor.get_stats()
            if perf_stats:
                stats['memory'] = perf_stats.get('memory', {})
                stats['cpu'] = perf_stats.get('cpu', {})
        except Exception:
            pass

        # Add cache stats if available
        try:
            from bot.services.cache.cache_service import get_cache_service
            cache = get_cache_service()
            stats['cache'] = cache.get_stats_info()
        except Exception:
            pass

        return web.json_response(stats)

    # ========================================
    # Health check helpers
    # ========================================

    async def _check_database(self) -> bool:
        """Check if database is accessible."""
        try:
            from bot.core.database import engine
            from sqlalchemy import text

            async with engine.connect() as conn:
                result = await conn.execute(text('SELECT 1'))
                return result.scalar() == 1
        except Exception as e:
            logger.warning('Database health check failed', error=str(e))
            return False

    async def _check_redis(self) -> bool:
        """Check if Redis is accessible."""
        try:
            from bot.core.redis_client import get_redis_client
            client = get_redis_client()
            if client.is_using_redis:
                # Ping Redis
                import redis.asyncio as aioredis
                # The client already has a connection, try a simple get
                await client.get('__health_check__')
                return True
            else:
                # Using in-memory cache — always "healthy"
                return True
        except Exception as e:
            logger.warning('Redis health check failed', error=str(e))
            return False

    def _get_uptime(self) -> float:
        """Get uptime in seconds."""
        if self._started_at is None:
            return 0
        return time.time() - self._started_at

    def _format_uptime(self) -> str:
        """Format uptime as human-readable string."""
        seconds = int(self._get_uptime())
        if seconds < 60:
            return f'{seconds}s'
        if seconds < 3600:
            return f'{seconds // 60}m {seconds % 60}s'
        if seconds < 86400:
            return f'{seconds // 3600}h {(seconds % 3600) // 60}m'
        return f'{seconds // 86400}d {(seconds % 86400) // 3600}h'


# ============================================
# Singleton
# ============================================

_health_server: Optional[HealthServer] = None


def get_health_server() -> HealthServer:
    """Get the singleton HealthServer instance."""
    global _health_server
    if _health_server is None:
        from bot.core.config import settings
        port = int(os.environ.get('HEALTH_CHECK_PORT', '8080'))
        _health_server = HealthServer(port=port)
    return _health_server
