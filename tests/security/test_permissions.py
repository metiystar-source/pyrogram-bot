"""
test_permissions.py

Tests for the Permission enum and permission groups.
"""

import pytest
from bot.services.security.permissions import (
    Permission,
    ALL_PERMISSIONS,
    MEDIA_PERMISSIONS,
    QUEUE_PERMISSIONS,
    VOICE_CHAT_PERMISSIONS,
    USER_MANAGEMENT_PERMISSIONS,
    BOT_MANAGEMENT_PERMISSIONS,
    get_permissions_by_category,
)


class TestPermission:

    def test_permission_values(self):
        assert Permission.USE_BOT.value == 'use_bot'
        assert Permission.PLAY_MEDIA.value == 'play_media'
        assert Permission.QUEUE_ADD.value == 'queue_add'
        assert Permission.VC_JOIN.value == 'vc_join'
        assert Permission.BAN_USER.value == 'ban_user'
        assert Permission.OWNER_ONLY.value == 'owner_only'

    def test_permission_str(self):
        assert str(Permission.USE_BOT) == 'use_bot'

    def test_permission_label_fa(self):
        assert 'ربات' in Permission.USE_BOT.label_fa
        assert 'پخش' in Permission.PLAY_MEDIA.label_fa
        assert 'صف' in Permission.QUEUE_ADD.label_fa

    def test_all_permissions_have_labels(self):
        for perm in Permission:
            assert perm.label_fa is not None
            assert len(perm.label_fa) > 0

    def test_permission_category(self):
        assert Permission.QUEUE_ADD.category == 'queue'
        assert Permission.VC_JOIN.category == 'voice_chat'
        assert Permission.PLAY_MEDIA.category == 'media'
        assert Permission.BAN_USER.category == 'user_management'
        assert Permission.VIEW_STATS.category == 'bot_management'
        assert Permission.USE_BOT.category == 'general'

    def test_all_permissions_are_frozen(self):
        with pytest.raises(AttributeError):
            ALL_PERMISSIONS.add(Permission.USE_BOT)  # type: ignore


class TestPermissionGroups:

    def test_media_permissions(self):
        assert Permission.PLAY_MEDIA in MEDIA_PERMISSIONS
        assert Permission.PAUSE_MEDIA in MEDIA_PERMISSIONS
        assert Permission.STOP_MEDIA in MEDIA_PERMISSIONS
        assert Permission.QUEUE_ADD not in MEDIA_PERMISSIONS

    def test_queue_permissions(self):
        assert Permission.QUEUE_ADD in QUEUE_PERMISSIONS
        assert Permission.QUEUE_SKIP in QUEUE_PERMISSIONS
        assert Permission.QUEUE_VOLUME in QUEUE_PERMISSIONS
        assert Permission.PLAY_MEDIA not in QUEUE_PERMISSIONS

    def test_voice_chat_permissions(self):
        assert Permission.VC_JOIN in VOICE_CHAT_PERMISSIONS
        assert Permission.VC_LEAVE in VOICE_CHAT_PERMISSIONS
        assert Permission.QUEUE_ADD not in VOICE_CHAT_PERMISSIONS

    def test_user_management_permissions(self):
        assert Permission.BAN_USER in USER_MANAGEMENT_PERMISSIONS
        assert Permission.PROMOTE_ADMIN in USER_MANAGEMENT_PERMISSIONS
        assert Permission.PLAY_MEDIA not in USER_MANAGEMENT_PERMISSIONS

    def test_bot_management_permissions(self):
        assert Permission.VIEW_STATS in BOT_MANAGEMENT_PERMISSIONS
        assert Permission.BROADCAST in BOT_MANAGEMENT_PERMISSIONS
        assert Permission.SHUTDOWN_BOT in BOT_MANAGEMENT_PERMISSIONS
        assert Permission.QUEUE_ADD not in BOT_MANAGEMENT_PERMISSIONS

    def test_all_permissions_contains_all(self):
        for perm in Permission:
            assert perm in ALL_PERMISSIONS

    def test_get_permissions_by_category(self):
        queue_perms = get_permissions_by_category('queue')
        assert len(queue_perms) > 0
        for perm in queue_perms:
            assert perm.category == 'queue'
