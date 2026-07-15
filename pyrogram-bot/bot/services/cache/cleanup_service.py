"""
cleanup_service.py

Periodic cleanup service for memory and cache management.

Runs background tasks to:
- Clean up expired cache entries (in-memory mode)
- Force garbage collection periodically
- Clean up old audit/event logs from DB
- Report memory usage trends

SOLID:
- Single Responsibility: only performs cleanup tasks
"""

import asyncio
from typing import Optional

from bot.core.config import settings
from bot.core.logger import logger
from bot.services.cache.cache_service import get_cache_service
from bot.services.cache.performance_monitor import get_performance_monitor


class CleanupService:
    """
    Background cleanup service.

    Runs periodic tasks to keep memory and cache usage bounded.
    """

    def __init__(
        self,
        gc_interval: Optional[int] = None,
        cache_cleanup_interval: Optional[int] = None,
        log_cleanup_interval: int = 3600,  # 1 hour
    ) -> None:
        self._gc_interval = gc_interval or settings.GC_INTERVAL_SECONDS
        self._cache_interval = cache_cleanup_interval or settings.CACHE_CLEANUP_INTERVAL
        self._log_interval = log_cleanup_interval

        self._gc_task: Optional[asyncio.Task[None]] = None
        self._cache_task: Optional[asyncio.Task[None]] = None
        self._log_task: Optional[asyncio.Task[None]] = None
        self._running = False

        # Stats
        self._gc_runs = 0
        self._cache_cleanups = 0
        self._log_cleanups = 0
        self._total_cache_expired = 0
        self._total_logs_deleted = 0

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        """Start all cleanup tasks."""
        if self._running:
            return

        self._running = True

        self._gc_task = asyncio.create_task(self._gc_loop())
        self._cache_task = asyncio.create_task(self._cache_loop())
        self._log_task = asyncio.create_task(self._log_loop())

        logger.info(
            'Cleanup service started',
            gc_interval=self._gc_interval,
            cache_interval=self._cache_interval,
            log_interval=self._log_interval,
        )

    async def stop(self) -> None:
        """Stop all cleanup tasks."""
        if not self._running:
            return

        self._running = False

        for task in [self._gc_task, self._cache_task, self._log_task]:
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        self._gc_task = None
        self._cache_task = None
        self._log_task = None

        logger.info('Cleanup service stopped')

    # ========================================
    # Garbage Collection Loop
    # ========================================

    async def _gc_loop(self) -> None:
        """Periodically force garbage collection."""
        import gc

        while self._running:
            try:
                await asyncio.sleep(self._gc_interval)

                # Collect GC stats before
                before = len(gc.get_objects())

                # Force collection
                collected = gc.collect()

                self._gc_runs += 1

                if collected > 0:
                    after = len(gc.get_objects())
                    logger.info(
                        'Garbage collection completed',
                        collected=collected,
                        objects_before=before,
                        objects_after=after,
                        freed=before - after,
                        run_number=self._gc_runs,
                    )

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('GC loop error', error=str(e))
                await asyncio.sleep(60)

    # ========================================
    # Cache Cleanup Loop
    # ========================================

    async def _cache_loop(self) -> None:
        """Periodically clean up expired cache entries."""
        while self._running:
            try:
                await asyncio.sleep(self._cache_interval)

                cache = get_cache_service()
                expired = await cache.cleanup_expired()

                self._cache_cleanups += 1
                self._total_cache_expired += expired

                if expired > 0:
                    logger.info(
                        'Cache cleanup completed',
                        expired=expired,
                        total_cleanups=self._cache_cleanups,
                        total_expired=self._total_cache_expired,
                    )

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('Cache cleanup loop error', error=str(e))
                await asyncio.sleep(60)

    # ========================================
    # Log Cleanup Loop
    # ========================================

    async def _log_loop(self) -> None:
        """Periodically clean up old audit and event logs from DB."""
        while self._running:
            try:
                await asyncio.sleep(self._log_interval)

                deleted = await self._cleanup_old_logs()

                self._log_cleanups += 1
                self._total_logs_deleted += deleted

                if deleted > 0:
                    logger.info(
                        'Log cleanup completed',
                        deleted=deleted,
                        total_cleanups=self._log_cleanups,
                        total_deleted=self._total_logs_deleted,
                    )

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('Log cleanup loop error', error=str(e))
                await asyncio.sleep(300)  # Wait 5 min before retry

    async def _cleanup_old_logs(self) -> int:
        """Clean up old audit and event logs."""
        total_deleted = 0

        try:
            from bot.core.database import async_session_factory
            from bot.repositories.audit_log_repository import AuditLogRepository
            from bot.repositories.event_log_repository import EventLogRepository

            async with async_session_factory() as session:
                # Clean audit logs (90 days)
                audit_repo = AuditLogRepository(session)
                audit_deleted = await audit_repo.delete_old(days=90)

                # Clean event logs (30 days)
                event_repo = EventLogRepository(session)
                event_deleted = await event_repo.delete_old(days=30)

                # Clean debug event logs
                debug_deleted = await event_repo.delete_debug_logs()

                await session.commit()

                total_deleted = audit_deleted + event_deleted + debug_deleted

        except Exception as e:
            logger.warning('Log cleanup failed', error=str(e))

        return total_deleted

    # ========================================
    # Manual cleanup
    # ========================================

    async def force_cleanup(self) -> dict:
        """Force all cleanup tasks to run immediately."""
        results = {}

        # GC
        monitor = get_performance_monitor()
        gc_result = await monitor.force_gc()
        results['gc'] = gc_result

        # Cache
        cache = get_cache_service()
        cache_expired = await cache.cleanup_expired()
        results['cache'] = {'expired': cache_expired}

        # Logs
        logs_deleted = await self._cleanup_old_logs()
        results['logs'] = {'deleted': logs_deleted}

        logger.info('Force cleanup completed', results=results)
        return results

    # ========================================
    # Stats
    # ========================================

    def get_stats(self) -> dict:
        """Get cleanup service statistics."""
        return {
            'running': self._running,
            'gc_runs': self._gc_runs,
            'cache_cleanups': self._cache_cleanups,
            'log_cleanups': self._log_cleanups,
            'total_cache_expired': self._total_cache_expired,
            'total_logs_deleted': self._total_logs_deleted,
            'intervals': {
                'gc_seconds': self._gc_interval,
                'cache_seconds': self._cache_interval,
                'log_seconds': self._log_interval,
            },
        }


# ============================================
# Singleton
# ============================================

_cleanup_service: Optional[CleanupService] = None


def get_cleanup_service() -> CleanupService:
    """Get the singleton CleanupService instance."""
    global _cleanup_service
    if _cleanup_service is None:
        _cleanup_service = CleanupService()
    return _cleanup_service
