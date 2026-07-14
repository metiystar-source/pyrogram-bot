"""
permissions.py

Granular permissions for the bot.

Each permission represents a specific action that can be performed.
Roles are collections of permissions.

SOLID:
- Single Responsibility: only defines permissions
- Open/Closed: new permissions can be added without modifying existing ones
"""

import enum
from typing import FrozenSet, Set


class Permission(str, enum.Enum):
    """
    Granular permissions for the bot.

    Naming convention: <CATEGORY>_<ACTION>
    """

    # ========================================
    # General
    # ========================================
    USE_BOT = 'use_bot'                    # Basic bot interaction
    VIEW_STATUS = 'view_status'            # View bot/queue/VC status

    # ========================================
    # Media Player
    # ========================================
    PLAY_MEDIA = 'play_media'              # Start playback
    PAUSE_MEDIA = 'pause_media'            # Pause playback
    RESUME_MEDIA = 'resume_media'          # Resume playback
    STOP_MEDIA = 'stop_media'              # Stop playback
    SEEK_MEDIA = 'seek_media'              # Seek to position

    # ========================================
    # Queue
    # ========================================
    QUEUE_ADD = 'queue_add'                # Add track to queue
    QUEUE_REMOVE = 'queue_remove'          # Remove track from queue
    QUEUE_CLEAR = 'queue_clear'            # Clear entire queue
    QUEUE_SKIP = 'queue_skip'              # Skip to next track
    QUEUE_PREVIOUS = 'queue_previous'      # Go to previous track
    QUEUE_JUMP = 'queue_jump'              # Jump to specific track
    QUEUE_LOOP = 'queue_loop'              # Change loop mode
    QUEUE_SHUFFLE = 'queue_shuffle'        # Toggle shuffle
    QUEUE_VOLUME = 'queue_volume'          # Change volume
    QUEUE_MUTE = 'queue_mute'              # Mute/unmute

    # ========================================
    # Voice Chat
    # ========================================
    VC_JOIN = 'vc_join'                    # Join voice chat
    VC_LEAVE = 'vc_leave'                  # Leave voice chat
    VC_RECONNECT = 'vc_reconnect'          # Reconnect voice chat
    VC_STATUS = 'vc_status'                # View VC status

    # ========================================
    # User Management
    # ========================================
    VIEW_USERS = 'view_users'              # View user list
    PROMOTE_ADMIN = 'promote_admin'        # Promote user to admin
    DEMOTE_ADMIN = 'demote_admin'          # Demote admin to user
    BAN_USER = 'ban_user'                  # Ban a user
    UNBAN_USER = 'unban_user'              # Unban a user

    # ========================================
    # Bot Management
    # ========================================
    VIEW_STATS = 'view_stats'              # View bot statistics
    BROADCAST = 'broadcast'                # Send broadcast message
    MANAGE_PERMISSIONS = 'manage_perms'    # Manage custom permissions
    SHUTDOWN_BOT = 'shutdown_bot'          # Shutdown the bot

    # ========================================
    # Owner-only (cannot be assigned to custom roles)
    # ========================================
    OWNER_ONLY = 'owner_only'              # Reserved for owner

    def __str__(self) -> str:
        return self.value

    @property
    def label_fa(self) -> str:
        """Persian label for this permission."""
        labels = {
            Permission.USE_BOT: 'استفاده از ربات',
            Permission.VIEW_STATUS: 'مشاهده وضعیت',
            Permission.PLAY_MEDIA: 'پخش رسانه',
            Permission.PAUSE_MEDIA: 'توقف موقت',
            Permission.RESUME_MEDIA: 'ادامه پخش',
            Permission.STOP_MEDIA: 'توقف پخش',
            Permission.SEEK_MEDIA: 'جابه‌جایی در رسانه',
            Permission.QUEUE_ADD: 'افزودن به صف',
            Permission.QUEUE_REMOVE: 'حذف از صف',
            Permission.QUEUE_CLEAR: 'پاک کردن صف',
            Permission.QUEUE_SKIP: 'رفتن به بعدی',
            Permission.QUEUE_PREVIOUS: 'رفتن به قبلی',
            Permission.QUEUE_JUMP: 'پرش به آهنگ',
            Permission.QUEUE_LOOP: 'تغییر تکرار',
            Permission.QUEUE_SHUFFLE: 'تغییر شافل',
            Permission.QUEUE_VOLUME: 'تنظیم صدا',
            Permission.QUEUE_MUTE: 'قطع/وصل صدا',
            Permission.VC_JOIN: 'اتصال به ویس',
            Permission.VC_LEAVE: 'خروج از ویس',
            Permission.VC_RECONNECT: 'اتصال مجدد ویس',
            Permission.VC_STATUS: 'مشاهده وضعیت ویس',
            Permission.VIEW_USERS: 'مشاهده کاربران',
            Permission.PROMOTE_ADMIN: 'ارتقا به ادمین',
            Permission.DEMOTE_ADMIN: 'تنزل ادمین',
            Permission.BAN_USER: 'مسدود کردن کاربر',
            Permission.UNBAN_USER: 'رفع مسدودیت',
            Permission.VIEW_STATS: 'مشاهده آمار',
            Permission.BROADCAST: 'پیام همگانی',
            Permission.MANAGE_PERMISSIONS: 'مدیریت دسترسی‌ها',
            Permission.SHUTDOWN_BOT: 'خاموش کردن ربات',
            Permission.OWNER_ONLY: 'ویژه مالک',
        }
        return labels.get(self, self.value)

    @property
    def category(self) -> str:
        """Get the category of this permission."""
        if self.value.startswith('queue_'):
            return 'queue'
        if self.value.startswith('vc_'):
            return 'voice_chat'
        if self.value in ('play_media', 'pause_media', 'resume_media', 'stop_media', 'seek_media'):
            return 'media'
        if self.value in ('view_users', 'promote_admin', 'demote_admin', 'ban_user', 'unban_user'):
            return 'user_management'
        if self.value in ('view_stats', 'broadcast', 'manage_perms', 'shutdown_bot'):
            return 'bot_management'
        return 'general'


# ============================================
# Permission Groups (for convenience)
# ============================================

ALL_PERMISSIONS: FrozenSet[Permission] = frozenset(Permission)

MEDIA_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.PLAY_MEDIA,
    Permission.PAUSE_MEDIA,
    Permission.RESUME_MEDIA,
    Permission.STOP_MEDIA,
    Permission.SEEK_MEDIA,
})

QUEUE_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.QUEUE_ADD,
    Permission.QUEUE_REMOVE,
    Permission.QUEUE_CLEAR,
    Permission.QUEUE_SKIP,
    Permission.QUEUE_PREVIOUS,
    Permission.QUEUE_JUMP,
    Permission.QUEUE_LOOP,
    Permission.QUEUE_SHUFFLE,
    Permission.QUEUE_VOLUME,
    Permission.QUEUE_MUTE,
})

VOICE_CHAT_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.VC_JOIN,
    Permission.VC_LEAVE,
    Permission.VC_RECONNECT,
    Permission.VC_STATUS,
})

USER_MANAGEMENT_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.VIEW_USERS,
    Permission.PROMOTE_ADMIN,
    Permission.DEMOTE_ADMIN,
    Permission.BAN_USER,
    Permission.UNBAN_USER,
})

BOT_MANAGEMENT_PERMISSIONS: FrozenSet[Permission] = frozenset({
    Permission.VIEW_STATS,
    Permission.BROADCAST,
    Permission.MANAGE_PERMISSIONS,
    Permission.SHUTDOWN_BOT,
})


def get_permissions_by_category(category: str) -> FrozenSet[Permission]:
    """Get all permissions in a category."""
    return frozenset(p for p in Permission if p.category == category)
