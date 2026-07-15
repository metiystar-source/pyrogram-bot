"""
Cache and performance optimization package.

Public API:
    CacheService — cache abstraction (Redis or in-memory)
    CachedSettingService — settings with cache
    CachedPermissionChecker — permissions with cache
    PerformanceMonitor — RAM/CPU monitoring
    CleanupService — periodic cleanup tasks
"""

from bot.services.cache.cache_service import (
    CacheService,
    CacheNamespace,
    get_cache_service,
)
from bot.services.cache.cached_setting_service import CachedSettingService
from bot.services.cache.cached_permission_checker import CachedPermissionChecker
from bot.services.cache.performance_monitor import (
    PerformanceMonitor,
    PerformanceSnapshot,
    get_performance_monitor,
)
from bot.services.cache.cleanup_service import (
    CleanupService,
    get_cleanup_service,
)

__all__ = [
    # Cache
    'CacheService',
    'CacheNamespace',
    'get_cache_service',
    # Cached services
    'CachedSettingService',
    'CachedPermissionChecker',
    # Performance
    'PerformanceMonitor',
    'PerformanceSnapshot',
    'get_performance_monitor',
    # Cleanup
    'CleanupService',
    'get_cleanup_service',
]
