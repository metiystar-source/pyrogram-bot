"""
performance.py

Performance and cache management command handlers:
- /perf     — show performance stats (RAM, CPU, cache)
- /cache    — show cache stats and clear cache
- /cleanup  — force cleanup (GC + cache + logs)

All commands are admin-only.

SOLID:
- Single Responsibility: each handler shows one aspect of performance
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User


class PerfCommand(BaseCommandHandler):
    """/perf — show performance statistics."""

    command = 'perf'
    description = 'نمایش آمار عملکرد (RAM/CPU)'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.cache.performance_monitor import get_performance_monitor

        monitor = get_performance_monitor()
        stats = monitor.get_stats()
        summary = monitor.get_summary()

        if not stats:
            await message.reply('📊 هنوز داده‌ای جمع‌آوری نشده است. لطفاً چند دقیقه صبر کنید.')
            return

        mem = stats.get('memory', {})
        cpu = stats.get('cpu', {})
        gc = stats.get('gc', {})
        cache = stats.get('cache', {})
        connections = stats.get('connections', {})

        text = (
            '📊 **آمار عملکرد ربات**\n\n'
            f'**حافظه:**\n'
            f'  • RSS: {mem.get("rss_mb", 0)} مگابایت\n'
            f'  • VMS: {mem.get("vms_mb", 0)} مگابایت\n'
            f'  • درصد: {mem.get("percent", 0)}%\n\n'
            f'**پردازنده:**\n'
            f'  • استفاده: {cpu.get("percent", 0)}%\n'
            f'  • هسته‌ها: {cpu.get("cores", 0)}\n\n'
            f'**کش:**\n'
            f'  • نوع: {cache.get("type", "نامشخص")}\n'
            f'  • تعداد: {cache.get("size", "نامشخص")}\n\n'
            f'**اتصالات دیتابیس:** {connections.get("db", "نامشخص")}\n\n'
            f'**Garbage Collection:**\n'
            f'  • آبجکت‌ها: {gc.get("objects", 0)}\n'
            f'  • مجموعه‌ها: {gc.get("collections", [0, 0, 0])}\n'
        )

        # Add summary if available
        if summary and 'memory' in summary:
            mem_sum = summary['memory']
            cpu_sum = summary['cpu']
            thresholds = summary.get('thresholds', {})

            text += (
                f'\n📈 **خلاصه (آخرین {summary.get("samples", 0)} نمونه):**\n'
                f'  • میانگین RAM: {mem_sum.get("avg_mb", 0)} مگابایت\n'
                f'  • حداکثر RAM: {mem_sum.get("max_mb", 0)} مگابایت\n'
                f'  • میانگین CPU: {cpu_sum.get("avg_percent", 0)}%\n'
                f'  • حداکثر CPU: {cpu_sum.get("max_percent", 0)}%\n'
            )

            if thresholds:
                text += (
                    f'\n⚠️ **آستانه‌های هشدار:**\n'
                    f'  • RAM: {thresholds.get("memory_warning_mb", 0)}MB / {thresholds.get("memory_critical_mb", 0)}MB\n'
                    f'  • CPU: {thresholds.get("cpu_warning_percent", 0)}% / {thresholds.get("cpu_critical_percent", 0)}%\n'
                )

        await message.reply(text)


class CacheCommand(BaseCommandHandler):
    """/cache — show cache stats or clear cache."""

    command = 'cache'
    description = 'مدیریت کش'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.cache.cache_service import get_cache_service

        cache = get_cache_service()
        stats = cache.get_stats_info()

        text = (
            '🗂 **آمار کش**\n\n'
            f'  • نوع: {stats.get("type", "نامشخص")}\n'
            f'  • متصل: {"✅" if stats.get("connected") else "❌"}\n'
        )

        if stats.get('type') == 'in_memory':
            text += f'  • تعداد آیتم‌ها: {stats.get("size", 0)}\n'

        # Check for /cache clear subcommand
        if message.command and len(message.command) > 1:
            action = message.command[1].lower()
            if action == 'clear':
                from bot.core.redis_client import get_redis_client
                client_redis = get_redis_client()
                await client_redis._fallback.flush()
                text += '\n✅ کش پاک شد.'
            elif action == 'cleanup':
                expired = await cache.cleanup_expired()
                text += f'\n✅ {expired} آیتم منقضی پاک شد.'
            else:
                text += '\n⚠️ دستور نامعتبر. استفاده: `/cache [clear|cleanup]`'

        await message.reply(text)


class CleanupCommand(BaseCommandHandler):
    """/cleanup — force cleanup (GC + cache + logs)."""

    command = 'cleanup'
    description = 'پاکسازی اجباری (GC + کش + لاگ‌ها)'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.cache.cleanup_service import get_cleanup_service

        cleanup = get_cleanup_service()
        status_msg = await message.reply('🔄 در حال پاکسازی...')

        results = await cleanup.force_cleanup()

        gc_result = results.get('gc', {})
        cache_result = results.get('cache', {})
        logs_result = results.get('logs', {})

        text = (
            '✅ **پاکسازی انجام شد**\n\n'
            f'**Garbage Collection:**\n'
            f'  • جمع‌آوری شده: {gc_result.get("collected", 0)}\n'
            f'  • آزاد شده: {gc_result.get("freed", 0)}\n\n'
            f'**کش:**\n'
            f'  • آیتم‌های منقضی: {cache_result.get("expired", 0)}\n\n'
            f'**لاگ‌های دیتابیس:**\n'
            f'  • حذف شده: {logs_result.get("deleted", 0)}\n'
        )

        await status_msg.edit(text)


class GcCommand(BaseCommandHandler):
    """/gc — force garbage collection only."""

    command = 'gc'
    description = 'اجبار garbage collection'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.cache.performance_monitor import get_performance_monitor

        monitor = get_performance_monitor()
        result = await monitor.force_gc()

        await message.reply(
            '♻️ **Garbage Collection**\n\n'
            f'  • جمع‌آوری شده: {result.get("collected", 0)}\n'
            f'  • آبجکت‌ها قبل: {result.get("objects_before", 0)}\n'
            f'  • آبجکت‌ها بعد: {result.get("objects_after", 0)}\n'
            f'  • آزاد شده: {result.get("freed", 0)}'
        )


# ========================================
# Registration
# ========================================

def register(app: Client) -> None:
    """Register all performance command handlers."""
    handlers = [
        PerfCommand(),
        CacheCommand(),
        CleanupCommand(),
        GcCommand(),
    ]

    for handler in handlers:
        @app.on_message(filters.command(handler.command))
        async def _wrapper(
            client: Client,
            message: Message,
            _h: BaseCommandHandler = handler,
        ) -> None:
            await _h.execute(client, message)

        logger.debug('Registered performance command', command=handler.command)
