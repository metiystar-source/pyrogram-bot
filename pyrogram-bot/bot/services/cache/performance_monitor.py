"""
performance_monitor.py

Monitors RAM and CPU usage of the bot.

Runs as a background task and logs warnings when:
- Memory usage exceeds threshold
- CPU usage exceeds threshold
- Connection pool is near capacity

Also provides a get_stats() method for the /perf command.

SOLID:
- Single Responsibility: only monitors performance
"""

import asyncio
import gc
import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import psutil  # type: ignore

from bot.core.config import settings
from bot.core.logger import logger
from bot.utils.time_utils import utcnow


@dataclass
class PerformanceSnapshot:
    """A snapshot of performance metrics at a point in time."""

    timestamp: datetime
    # Memory
    rss_mb: float  # Resident Set Size in MB
    vms_mb: float  # Virtual Memory Size in MB
    memory_percent: float  # % of total system memory
    # CPU
    cpu_percent: float  # % CPU usage by this process
    cpu_count: int  # Number of CPU cores
    # Connections
    db_connections: Optional[int] = None
    cache_size: Optional[int] = None
    cache_type: Optional[str] = None
    # Garbage collection
    gc_objects: int = field(default=0)
    gc_collections: tuple = field(default_factory=lambda: (0, 0, 0))

    def to_dict(self) -> dict:
        return {
            'timestamp': self.timestamp.isoformat(),
            'memory': {
                'rss_mb': round(self.rss_mb, 1),
                'vms_mb': round(self.vms_mb, 1),
                'percent': round(self.memory_percent, 1),
            },
            'cpu': {
                'percent': round(self.cpu_percent, 1),
                'cores': self.cpu_count,
            },
            'connections': {
                'db': self.db_connections,
            },
            'cache': {
                'size': self.cache_size,
                'type': self.cache_type,
            },
            'gc': {
                'objects': self.gc_objects,
                'collections': list(self.gc_collections),
            },
        }


class PerformanceMonitor:
    """
    Background performance monitor.

    Periodically collects performance metrics and logs warnings
    when thresholds are exceeded.
    """

    # Warning thresholds
    MEMORY_WARNING_MB = 256  # Warn if RSS > 256 MB
    MEMORY_CRITICAL_MB = 512  # Critical if RSS > 512 MB
    CPU_WARNING_PERCENT = 80  # Warn if CPU > 80%
    CPU_CRITICAL_PERCENT = 95  # Critical if CPU > 95%

    def __init__(self, interval_seconds: Optional[int] = None) -> None:
        self._interval = interval_seconds or settings.PERFORMANCE_MONITOR_INTERVAL
        self._process: Optional[psutil.Process] = None
        self._monitor_task: Optional[asyncio.Task[None]] = None
        self._running = False
        self._last_snapshot: Optional[PerformanceSnapshot] = None
        self._snapshots: list[PerformanceSnapshot] = []
        self._max_snapshots = 144  # Keep last 144 (24h at 10min interval)

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def last_snapshot(self) -> Optional[PerformanceSnapshot]:
        return self._last_snapshot

    async def start(self) -> None:
        """Start the performance monitor."""
        if self._running:
            return

        self._process = psutil.Process(os.getpid())
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info('Performance monitor started', interval=self._interval)

    async def stop(self) -> None:
        """Stop the performance monitor."""
        if not self._running:
            return

        self._running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

        logger.info('Performance monitor stopped')

    async def _monitor_loop(self) -> None:
        """Background monitoring loop."""
        while self._running:
            try:
                snapshot = self.collect_snapshot()
                self._last_snapshot = snapshot

                # Keep history
                self._snapshots.append(snapshot)
                if len(self._snapshots) > self._max_snapshots:
                    self._snapshots.pop(0)

                # Check thresholds
                self._check_thresholds(snapshot)

                await asyncio.sleep(self._interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('Performance monitor error', error=str(e))
                await asyncio.sleep(30)  # Wait before retrying

    def collect_snapshot(self) -> PerformanceSnapshot:
        """Collect a performance snapshot and store it as the last snapshot."""
        if self._process is None:
            self._process = psutil.Process(os.getpid())

        # Memory info
        mem_info = self._process.memory_info()
        rss_mb = mem_info.rss / (1024 * 1024)
        vms_mb = mem_info.vms / (1024 * 1024)
        mem_percent = self._process.memory_percent()

        # CPU info
        cpu_percent = self._process.cpu_percent(interval=1.0)
        cpu_count = os.cpu_count() or 1

        # GC info
        gc_stats = gc.get_count()
        gc_objects = len(gc.get_objects())

        # Cache info (try to get from CacheService)
        cache_size = None
        cache_type = None
        try:
            from bot.services.cache.cache_service import get_cache_service
            cache = get_cache_service()
            stats = cache.get_stats_info()
            cache_type = stats.get('type')
            cache_size = stats.get('size')
        except Exception:
            pass

        # DB connections (try to get from engine pool)
        db_connections = None
        try:
            from bot.core.database import engine
            pool = engine.pool
            db_connections = pool.size() + pool.checkedin()
        except Exception:
            pass

        snapshot = PerformanceSnapshot(
            timestamp=utcnow(),
            rss_mb=rss_mb,
            vms_mb=vms_mb,
            memory_percent=mem_percent,
            cpu_percent=cpu_percent,
            cpu_count=cpu_count,
            db_connections=db_connections,
            cache_size=cache_size,
            cache_type=cache_type,
            gc_objects=gc_objects,
            gc_collections=gc_stats,
        )

        # Store as last snapshot
        self._last_snapshot = snapshot

        # Add to history (even if not running in monitor loop)
        self._snapshots.append(snapshot)
        if len(self._snapshots) > self._max_snapshots:
            self._snapshots.pop(0)

        return snapshot

    def _check_thresholds(self, snapshot: PerformanceSnapshot) -> None:
        """Check if any thresholds are exceeded and log warnings."""
        # Memory checks
        if snapshot.rss_mb >= self.MEMORY_CRITICAL_MB:
            logger.error(
                'Critical memory usage',
                rss_mb=round(snapshot.rss_mb, 1),
                threshold=self.MEMORY_CRITICAL_MB,
            )
        elif snapshot.rss_mb >= self.MEMORY_WARNING_MB:
            logger.warning(
                'High memory usage',
                rss_mb=round(snapshot.rss_mb, 1),
                threshold=self.MEMORY_WARNING_MB,
            )

        # CPU checks
        if snapshot.cpu_percent >= self.CPU_CRITICAL_PERCENT:
            logger.error(
                'Critical CPU usage',
                cpu_percent=round(snapshot.cpu_percent, 1),
                threshold=self.CPU_CRITICAL_PERCENT,
            )
        elif snapshot.cpu_percent >= self.CPU_WARNING_PERCENT:
            logger.warning(
                'High CPU usage',
                cpu_percent=round(snapshot.cpu_percent, 1),
                threshold=self.CPU_WARNING_PERCENT,
            )

    def get_stats(self) -> dict:
        """Get current performance stats."""
        if self._last_snapshot:
            return self._last_snapshot.to_dict()
        return {}

    def get_history(self, count: int = 10) -> list[dict]:
        """Get recent performance snapshots."""
        recent = self._snapshots[-count:] if count > 0 else self._snapshots
        return [s.to_dict() for s in recent]

    def get_summary(self) -> dict:
        """Get a summary of performance over time."""
        if not self._snapshots:
            return {'message': 'No data yet'}

        rss_values = [s.rss_mb for s in self._snapshots]
        cpu_values = [s.cpu_percent for s in self._snapshots]

        return {
            'samples': len(self._snapshots),
            'memory': {
                'current_mb': round(rss_values[-1], 1) if rss_values else 0,
                'avg_mb': round(sum(rss_values) / len(rss_values), 1) if rss_values else 0,
                'max_mb': round(max(rss_values), 1) if rss_values else 0,
                'min_mb': round(min(rss_values), 1) if rss_values else 0,
            },
            'cpu': {
                'current_percent': round(cpu_values[-1], 1) if cpu_values else 0,
                'avg_percent': round(sum(cpu_values) / len(cpu_values), 1) if cpu_values else 0,
                'max_percent': round(max(cpu_values), 1) if cpu_values else 0,
            },
            'thresholds': {
                'memory_warning_mb': self.MEMORY_WARNING_MB,
                'memory_critical_mb': self.MEMORY_CRITICAL_MB,
                'cpu_warning_percent': self.CPU_WARNING_PERCENT,
                'cpu_critical_percent': self.CPU_CRITICAL_PERCENT,
            },
        }

    async def force_gc(self) -> dict:
        """Force garbage collection and return stats."""
        before = len(gc.get_objects())
        collected = gc.collect()
        after = len(gc.get_objects())

        logger.info('Forced garbage collection', collected=collected, before=before, after=after)

        return {
            'collected': collected,
            'objects_before': before,
            'objects_after': after,
            'freed': before - after,
        }


# ============================================
# Singleton
# ============================================

_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get the singleton PerformanceMonitor instance."""
    global _monitor
    if _monitor is None:
        _monitor = PerformanceMonitor()
    return _monitor
