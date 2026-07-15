"""
voice_chat.py

Voice chat command handlers:
- /vc_join  — join the voice chat in the current group
- /vc_leave — leave the voice chat
- /vc_status — show connection status
- /vc_reconnect — manually trigger reconnection

All commands are admin-only and only work in groups.

SOLID:
- Single Responsibility: each handler does one VC operation
- Dependency Inversion: depends on VoiceChatManager
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User
from bot.services.voice.exceptions import (
    VoiceChatAlreadyConnectedError,
    VoiceChatClientNotInitializedError,
    VoiceChatConnectionFailedError,
    VoiceChatNotFoundError,
)


class VcJoinCommand(BaseCommandHandler):
    """/vc_join — join the voice chat in the current group."""

    command = 'vc_join'
    description = 'اتصال به voice chat گروه'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # Only works in groups
        if message.chat.type.value not in ('group', 'supergroup'):
            await message.reply(Messages.VC_NOT_IN_GROUP)
            return

        chat_id = message.chat.id

        # Get the voice chat manager from the app
        from bot.services.voice.registry import get_voice_chat_manager
        manager = get_voice_chat_manager()

        if manager is None or not manager.is_started:
            await message.reply(Messages.VC_NOT_STARTED)
            return

        # Send "joining" message
        status_msg = await message.reply(Messages.VC_JOINING)

        try:
            success = await manager.join(chat_id)
            if success:
                await status_msg.edit(Messages.VC_JOINED)
        except VoiceChatAlreadyConnectedError:
            await status_msg.edit(Messages.VC_ALREADY_CONNECTED)
        except VoiceChatNotFoundError:
            await status_msg.edit(Messages.VC_NOT_FOUND)
        except VoiceChatConnectionFailedError as e:
            logger.error('VC join failed', chat_id=chat_id, error=str(e))
            await status_msg.edit(Messages.VC_JOIN_FAILED)


class VcLeaveCommand(BaseCommandHandler):
    """/vc_leave — leave the voice chat."""

    command = 'vc_leave'
    description = 'خروج از voice chat'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if message.chat.type.value not in ('group', 'supergroup'):
            await message.reply(Messages.VC_NOT_IN_GROUP)
            return

        chat_id = message.chat.id

        from bot.services.voice.registry import get_voice_chat_manager
        manager = get_voice_chat_manager()

        if manager is None or not manager.is_started:
            await message.reply(Messages.VC_NOT_STARTED)
            return

        success = await manager.leave(chat_id, reason='manual /vc_leave')

        if success:
            await message.reply(Messages.VC_LEFT)
        else:
            await message.reply(Messages.VC_NOT_CONNECTED)


class VcStatusCommand(BaseCommandHandler):
    """/vc_status — show voice chat connection status."""

    command = 'vc_status'
    description = 'نمایش وضعیت voice chat'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.voice.registry import get_voice_chat_manager
        manager = get_voice_chat_manager()

        if manager is None or not manager.is_started:
            await message.reply(Messages.VC_NOT_STARTED)
            return

        # If in a group, show status for that chat
        if message.chat.type.value in ('group', 'supergroup'):
            status = await manager.get_status(message.chat.id)
            await message.reply(Messages.vc_status(status))
        else:
            # In private chat, show all status
            all_status = await manager.get_all_status()
            await message.reply(Messages.vc_all_status(all_status))


class VcReconnectCommand(BaseCommandHandler):
    """/vc_reconnect — manually trigger reconnection."""

    command = 'vc_reconnect'
    description = 'تلاش مجدد برای اتصال به voice chat'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if message.chat.type.value not in ('group', 'supergroup'):
            await message.reply(Messages.VC_NOT_IN_GROUP)
            return

        chat_id = message.chat.id

        from bot.services.voice.registry import get_voice_chat_manager
        manager = get_voice_chat_manager()

        if manager is None or not manager.is_started:
            await message.reply(Messages.VC_NOT_STARTED)
            return

        status_msg = await message.reply(Messages.VC_RECONNECTING)

        success = await manager.reconnect(chat_id)

        if success:
            await status_msg.edit(Messages.VC_RECONNECT_SUCCESS)
        else:
            await status_msg.edit(Messages.VC_RECONNECT_FAILED)


# ========================================
# Registration
# ========================================

def register(app: Client) -> None:
    """Register all voice chat command handlers."""
    handlers = [
        VcJoinCommand(),
        VcLeaveCommand(),
        VcStatusCommand(),
        VcReconnectCommand(),
    ]

    for handler in handlers:
        # VC commands work in both private (status) and groups (join/leave)
        @app.on_message(filters.command(handler.command))
        async def _wrapper(
            client: Client,
            message: Message,
            _h: BaseCommandHandler = handler,
        ) -> None:
            await _h.execute(client, message)

        logger.debug('Registered VC command', command=handler.command)
