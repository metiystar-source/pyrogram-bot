"""
test_performance_monitor.py

Tests for PerformanceMonitor and CleanupService.
"""

import asyncio
import pytest

from bot.services.cache.performance_monitor import (
    PerformanceMonitor,
    PerformanceSnapshot,
    get_performance_monitor,
)
from bot.services.cache.cleanup_service import (
    CleanupService,
    get_cleanup_service,
)


class TestPerformanceMonitor:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        monitor = PerformanceMonitor(interval_seconds=1)
        assert monitor.is_running is False

        await monitor.start()
        assert monitor.is_running is True

        await monitor.stop()
        assert monitor.is_running is False

    @pytest.mark.asyncio
    async def test_collect_snapshot(self):
        monitor = PerformanceMonitor()
        snapshot = monitor.collect_snapshot()

        assert snapshot is not None
        assert snapshot.rss_mb > 0
        assert snapshot.cpu_percent >= 0
        assert snapshot.cpu_count > 0
        assert snapshot.gc_objects > 0

    @pytest.mark.asyncio
    async def test_get_stats_empty(self):
        monitor = PerformanceMonitor()
        stats = monitor.get_stats()
        assert stats == {}

    @pytest.mark.asyncio
    async def test_get_stats_after_snapshot(self):
        monitor = PerformanceMonitor()
        monitor.collect_snapshot()  # Manually collect
        stats = monitor.get_stats()

        assert 'memory' in stats
        assert 'cpu' in stats
        assert 'rss_mb' in stats['memory']

    @pytest.mark.asyncio
    async def test_get_summary_empty(self):
        monitor = PerformanceMonitor()
        summary = monitor.get_summary()
        assert 'message' in summary

    @pytest.mark.asyncio
    async def test_get_summary_with_data(self):
        monitor = PerformanceMonitor()
        # Collect a few snapshots
        for _ in range(3):
            monitor.collect_snapshot()

        summary = monitor.get_summary()
        assert 'samples' in summary
        assert summary['samples'] == 3
        assert 'memory' in summary
        assert 'cpu' in summary

    @pytest.mark.asyncio
    async def test_force_gc(self):
        monitor = PerformanceMonitor()
        result = await monitor.force_gc()

        assert 'collected' in result
        assert 'objects_before' in result
        assert 'objects_after' in result
        assert 'freed' in result

    @pytest.mark.asyncio
    async def test_get_history(self):
        monitor = PerformanceMonitor()
        # Collect some snapshots
        for _ in range(5):
            monitor.collect_snapshot()

        history = monitor.get_history(count=3)
        assert len(history) == 3

    @pytest.mark.asyncio
    async def test_thresholds(self):
        assert PerformanceMonitor.MEMORY_WARNING_MB > 0
        assert PerformanceMonitor.MEMORY_CRITICAL_MB > PerformanceMonitor.MEMORY_WARNING_MB
        assert PerformanceMonitor.CPU_WARNING_PERCENT > 0
        assert PerformanceMonitor.CPU_CRITICAL_PERCENT > PerformanceMonitor.CPU_WARNING_PERCENT


class TestPerformanceSnapshot:

    def test_to_dict(self):
        from datetime import timezone, datetime
        snapshot = PerformanceSnapshot(
            timestamp=datetime.now(timezone.utc),
            rss_mb=100.5,
            vms_mb=200.0,
            memory_percent=5.0,
            cpu_percent=10.0,
            cpu_count=4,
            gc_objects=1000,
        )

        d = snapshot.to_dict()
        assert d['memory']['rss_mb'] == 100.5
        assert d['cpu']['cores'] == 4
        assert d['gc']['objects'] == 1000


class TestCleanupService:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        service = CleanupService(gc_interval=1, cache_cleanup_interval=1, log_cleanup_interval=1)
        assert service.is_running is False

        await service.start()
        assert service.is_running is True

        await service.stop()
        assert service.is_running is False

    @pytest.mark.asyncio
    async def test_double_start_is_safe(self):
        service = CleanupService(gc_interval=1, cache_cleanup_interval=1, log_cleanup_interval=1)
        await service.start()
        await service.start()  # Should not raise
        await service.stop()

    @pytest.mark.asyncio
    async def test_double_stop_is_safe(self):
        service = CleanupService()
        await service.start()
        await service.stop()
        await service.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_get_stats(self):
        service = CleanupService()
        stats = service.get_stats()

        assert 'running' in stats
        assert 'gc_runs' in stats
        assert 'cache_cleanups' in stats
        assert 'intervals' in stats

    @pytest.mark.asyncio
    async def test_force_cleanup(self):
        service = CleanupService()
        results = await service.force_cleanup()

        assert 'gc' in results
        assert 'cache' in results
        assert 'logs' in results
        assert 'collected' in results['gc']

    @pytest.mark.asyncio
    async def test_gc_loop_runs(self):
        """Test that GC loop actually runs."""
        service = CleanupService(
            gc_interval=1,  # Run every 1 second
            cache_cleanup_interval=999,
            log_cleanup_interval=999,
        )

        await service.start()
        await asyncio.sleep(2)  # Give it time to run at least once
        await service.stop()

        assert service._gc_runs > 0

    @pytest.mark.asyncio
    async def test_cache_loop_runs(self):
        """Test that cache cleanup loop actually runs."""
        service = CleanupService(
            gc_interval=999,
            cache_cleanup_interval=1,  # Run every 1 second
            log_cleanup_interval=999,
        )

        await service.start()
        await asyncio.sleep(2)
        await service.stop()

        assert service._cache_cleanups > 0
