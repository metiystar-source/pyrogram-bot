"""
admin.py

Admin commands:
- /admin - show admin panel
- /stats - show bot statistics
- /promote @username - promote user to admin
- /demote @username - demote admin to user
- /ban @username - ban a user
- /unban @username - unban a user

All commands require admin or owner role.
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.keyboards.inline import admin_panel_keyboard
from bot.models.user import User, UserRole
from bot.services.user_service import UserService


class AdminCommand(BaseCommandHandler):
    """/admin - show admin panel."""

    command = 'admin'
    description = 'پنل مدیریت'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        await message.reply(
            Messages.ADMIN_PANEL,
            reply_markup=admin_panel_keyboard(),
        )


class StatsCommand(BaseCommandHandler):
    """/stats - show bot statistics."""

    command = 'stats'
    description = 'آمار ربات'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        async with async_session_factory() as session:
            service = UserService(session)
            stats = await service.get_stats()
        await message.reply(Messages.stats(stats))


class PromoteCommand(BaseCommandHandler):
    """/promote @username - promote user to admin."""

    command = 'promote'
    description = 'ارتقای کاربر به ادمین'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # Parse target username
        if not message.command or len(message.command) < 2:
            await message.reply(
                '❌ نحوه استفاده: `/promote @username`\n'
                'یا در ریپلای روی پیام کاربر: `/promote`'
            )
            return

        target_username = message.command[1].lstrip('@').lower()

        async with async_session_factory() as session:
            service = UserService(session)
            target = await service.user_service.get_by_username(target_username)

            if not target:
                await message.reply(Messages.USER_NOT_FOUND)
                return

            if target.is_admin:
                await message.reply(Messages.USER_ALREADY_ADMIN)
                return

            await service.promote_to_admin(target.telegram_id)

        await message.reply(
            f'{Messages.USER_PROMOTED}\n'
            f'👤 کاربر: {target.full_name} (@{target.username or "—"})'
        )


class DemoteCommand(BaseCommandHandler):
    """/demote @username - demote admin to user."""

    command = 'demote'
    description = 'تنزل ادمین به کاربر'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if not message.command or len(message.command) < 2:
            await message.reply('❌ نحوه استفاده: `/demote @username`')
            return

        target_username = message.command[1].lstrip('@').lower()

        async with async_session_factory() as session:
            service = UserService(session)
            target = await service.user_service.get_by_username(target_username)

            if not target:
                await message.reply(Messages.USER_NOT_FOUND)
                return

            if not target.is_admin:
                await message.reply(Messages.USER_NOT_ADMIN)
                return

            if target.is_owner:
                await message.reply('❌ نمی‌توان مالک ربات را تنزل داد.')
                return

            await service.demote_to_user(target.telegram_id)

        await message.reply(
            f'{Messages.USER_DEMOTED}\n'
            f'👤 کاربر: {target.full_name} (@{target.username or "—"})'
        )


class BanCommand(BaseCommandHandler):
    """/ban @username - ban a user."""

    command = 'ban'
    description = 'مسدود کردن کاربر'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if not message.command or len(message.command) < 2:
            await message.reply('❌ نحوه استفاده: `/ban @username`')
            return

        target_username = message.command[1].lstrip('@').lower()

        async with async_session_factory() as session:
            service = UserService(session)
            target = await service.user_service.get_by_username(target_username)

            if not target:
                await message.reply(Messages.USER_NOT_FOUND)
                return

            if target.is_owner:
                await message.reply('❌ نمی‌توان مالک ربات را مسدود کرد.')
                return

            try:
                await service.ban_user(target.telegram_id)
            except ValueError as e:
                await message.reply(f'❌ {e}')
                return

        await message.reply(
            f'{Messages.USER_BANNED}\n'
            f'👤 کاربر: {target.full_name} (@{target.username or "—"})'
        )


class UnbanCommand(BaseCommandHandler):
    """/unban @username - unban a user."""

    command = 'unban'
    description = 'رفع مسدودیت کاربر'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if not message.command or len(message.command) < 2:
            await message.reply('❌ نحوه استفاده: `/unban @username`')
            return

        target_username = message.command[1].lstrip('@').lower()

        async with async_session_factory() as session:
            service = UserService(session)
            target = await service.user_service.get_by_username(target_username)

            if not target:
                await message.reply(Messages.USER_NOT_FOUND)
                return

            await service.unban_user(target.telegram_id)

        await message.reply(
            f'{Messages.USER_UNBANNED}\n'
            f'👤 کاربر: {target.full_name} (@{target.username or "—"})'
        )


# ========================================
# Registration
# ========================================

def register(app: Client) -> None:
    """Register all admin command handlers."""
    handlers = [
        AdminCommand(),
        StatsCommand(),
        PromoteCommand(),
        DemoteCommand(),
        BanCommand(),
        UnbanCommand(),
    ]

    for handler in handlers:
        @app.on_message(
            filters.command(handler.command) & filters.private
        )
        async def _wrapper(
            client: Client,
            message: Message,
            _h: BaseCommandHandler = handler,
        ) -> None:
            await _h.execute(client, message)

        logger.debug('Registered admin command', command=handler.command)
