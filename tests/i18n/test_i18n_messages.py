"""
test_i18n_messages.py

Tests for i18n message formatting.

Tests:
- All message constants exist
- Dynamic message formatting (profile, status, stats)
- Edge cases in formatting (empty data, None values)
- Persian text correctness
"""

import pytest
from bot.i18n.messages import Messages
from bot.models.user import User, UserRole
from datetime import datetime


class TestMessageConstants:

    def test_welcome_message_exists(self):
        assert hasattr(Messages, 'WELCOME')
        assert len(Messages.WELCOME) > 0

    def test_help_messages_exist(self):
        assert hasattr(Messages, 'HELP_USER')
        assert hasattr(Messages, 'HELP_ADMIN')

    def test_error_messages_exist(self):
        assert hasattr(Messages, 'ERROR_OCCURRED')
        assert hasattr(Messages, 'PERMISSION_DENIED')

    def test_vc_messages_exist(self):
        assert hasattr(Messages, 'VC_JOINING')
        assert hasattr(Messages, 'VC_JOINED')
        assert hasattr(Messages, 'VC_LEFT')
        assert hasattr(Messages, 'VC_NOT_CONNECTED')
        assert hasattr(Messages, 'VC_NOT_FOUND')

    def test_mp_messages_exist(self):
        assert hasattr(Messages, 'MP_NOT_STARTED')
        assert hasattr(Messages, 'MP_NOT_PLAYING')
        assert hasattr(Messages, 'MP_ALREADY_PLAYING')
        assert hasattr(Messages, 'MP_PLAYING')

    def test_queue_messages_exist(self):
        assert hasattr(Messages, 'QUEUE_EMPTY')
        assert hasattr(Messages, 'QUEUE_NOT_STARTED')
        assert hasattr(Messages, 'QUEUE_ADDED')

    def test_security_messages_exist(self):
        assert hasattr(Messages, 'SEC_PERMISSION_DENIED')
        assert hasattr(Messages, 'SEC_BANNED')
        assert hasattr(Messages, 'SEC_USER_NOT_FOUND')


class TestDynamicMessageFormatting:

    def test_welcome_format(self):
        text = Messages.WELCOME.format(
            name='Ali',
            bot_name='Test Bot',
        )
        assert 'Ali' in text
        assert 'Test Bot' in text

    def test_welcome_back_format(self):
        text = Messages.WELCOME_BACK.format(name='Ali')
        assert 'Ali' in text

    def test_queue_added_format(self):
        text = Messages.QUEUE_ADDED.format(position=3)
        assert '3' in text

    def test_queue_removed_format(self):
        text = Messages.QUEUE_REMOVED.format(title='My Song')
        assert 'My Song' in text

    def test_queue_volume_set_format(self):
        text = Messages.QUEUE_VOLUME_SET.format(volume=75)
        assert '75' in text

    def test_queue_loop_changed_format(self):
        text = Messages.QUEUE_LOOP_CHANGED.format(label='🔁 همه آهنگ‌ها')
        assert 'همه' in text

    def test_queue_jumped_format(self):
        text = Messages.QUEUE_JUMPED.format(position=2, title='Test Song')
        assert '2' in text
        assert 'Test Song' in text


class TestProfileFormatting:

    def _make_user(self, **overrides) -> User:
        defaults = {
            'telegram_id': 123456789,
            'first_name': 'Test',
            'last_name': 'User',
            'username': 'testuser',
            'role': UserRole.USER,
            'is_active': True,
            'total_commands': 42,
            'created_at': datetime(2024, 1, 1),
            'updated_at': datetime(2024, 6, 15),
            'last_activity': datetime(2024, 6, 15, 12, 0),
        }
        defaults.update(overrides)
        return User(**defaults)

    def test_profile_with_full_data(self):
        user = self._make_user()
        text = Messages.profile(user)
        assert 'Test User' in text
        assert '123456789' in text
        assert 'testuser' in text

    def test_profile_admin_role(self):
        user = self._make_user(role=UserRole.ADMIN)
        text = Messages.profile(user)
        assert 'ادمین' in text

    def test_profile_owner_role(self):
        user = self._make_user(role=UserRole.OWNER)
        text = Messages.profile(user)
        assert 'مالک' in text

    def test_profile_banned_role(self):
        user = self._make_user(role=UserRole.BANNED)
        text = Messages.profile(user)
        assert 'مسدود' in text

    def test_profile_no_username(self):
        user = self._make_user(username=None)
        text = Messages.profile(user)
        # Should still render without error
        assert len(text) > 0

    def test_profile_no_last_name(self):
        user = self._make_user(last_name=None)
        text = Messages.profile(user)
        assert 'Test' in text


class TestStatsFormatting:

    def test_stats_with_data(self):
        stats = {
            'total': 100,
            'admins': 5,
            'banned': 3,
            'active': 92,
        }
        text = Messages.stats(stats)
        assert '100' in text
        assert '5' in text
        assert '3' in text

    def test_stats_empty(self):
        stats = {
            'total': 0,
            'admins': 0,
            'banned': 0,
            'active': 0,
        }
        text = Messages.stats(stats)
        assert '0' in text


class TestQueueStatusFormatting:

    def test_queue_status_empty(self):
        status = {
            'chat_id': 123,
            'state': 'idle',
            'state_label': '💤 متوقف',
            'size': 0,
            'loop_label': '🔁 خاموش',
            'shuffle_label': '🔀 خاموش',
            'volume': {'volume': 100, 'is_muted': False},
        }
        text = Messages.queue_status(status)
        assert 'متوقف' in text

    def test_queue_status_playing(self):
        status = {
            'chat_id': 123,
            'state': 'playing',
            'state_label': '▶️ در حال پخش',
            'size': 5,
            'loop_label': '🔁 همه',
            'shuffle_label': '🔀 روشن',
            'volume': {'volume': 75, 'is_muted': False},
            'current_track': {'title': 'My Song', 'duration': '03:30'},
            'upcoming': [
                {'title': 'Song 2', 'duration': '04:00'},
                {'title': 'Song 3', 'duration': '02:45'},
            ],
        }
        text = Messages.queue_status(status)
        assert 'در حال پخش' in text
        assert 'My Song' in text
        assert 'Song 2' in text

    def test_queue_status_muted(self):
        status = {
            'chat_id': 123,
            'state': 'playing',
            'state_label': '▶️ در حال پخش',
            'size': 1,
            'loop_label': '🔁 خاموش',
            'shuffle_label': '🔀 خامود',
            'volume': {'volume': 0, 'is_muted': True},
        }
        text = Messages.queue_status(status)
        assert 'بی‌صدا' in text


class TestQueueListFormatting:

    def test_empty_queue(self):
        text = Messages.queue_list([], current_position=-1)
        assert 'خالی' in text

    def test_queue_with_tracks(self):
        tracks = [
            {'title': 'Song 1', 'duration': '03:30'},
            {'title': 'Song 2', 'duration': '04:00'},
            {'title': 'Song 3', 'duration': '02:45'},
        ]
        text = Messages.queue_list(tracks, current_position=1)
        assert 'Song 1' in text
        assert 'Song 2' in text
        assert 'در حال پخش' in text

    def test_queue_with_many_tracks(self):
        tracks = [
            {'title': f'Song {i}', 'duration': '03:00'}
            for i in range(25)
        ]
        text = Messages.queue_list(tracks, current_position=-1)
        # Should show max 20 tracks
        assert 'Song 0' in text
        assert 'Song 19' in text
        assert 'آهنگ دیگر' in text  # "... و N آهنگ دیگر"

    def test_queue_with_missing_data(self):
        """Tracks with missing fields should still render."""
        tracks = [
            {'title': 'Song 1'},  # No duration
            {},  # Empty dict
        ]
        text = Messages.queue_list(tracks, current_position=-1)
        assert len(text) > 0  # Should not crash


class TestVCStatusFormatting:

    def test_vc_status_connected(self):
        status = {
            'chat_id': 123,
            'connected': True,
            'state_label': '✅ متصل',
            'reconnect_attempts': 2,
            'total_reconnects': 5,
            'last_joined_at': '2024-01-01T10:00:00',
        }
        text = Messages.vc_status(status)
        assert 'متصل' in text
        assert '123' in text

    def test_vc_status_disconnected(self):
        status = {
            'chat_id': 123,
            'connected': False,
            'state_label': '💤 غیرفعال',
        }
        text = Messages.vc_status(status)
        assert 'غیرفعال' in text


class TestNowPlayingFormatting:

    def test_mp_now_playing_audio(self):
        info = {
            'media': {
                'title': 'Test Song',
                'duration_formatted': '03:30',
                'media_type': 'audio',
            },
            'quality': 'high',
        }
        text = Messages.mp_now_playing(info)
        assert 'Test Song' in text
        assert '03:30' in text
        assert '🎵' in text  # Audio icon

    def test_mp_now_playing_video(self):
        info = {
            'media': {
                'title': 'Test Video',
                'duration_formatted': '10:00',
                'media_type': 'video',
            },
            'quality': 'medium',
        }
        text = Messages.mp_now_playing(info)
        assert 'Test Video' in text
        assert '🎬' in text  # Video icon

    def test_mp_now_playing_missing_data(self):
        info = {
            'media': {},
            'quality': 'medium',
        }
        text = Messages.mp_now_playing(info)
        assert len(text) > 0  # Should not crash
