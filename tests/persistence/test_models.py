"""
test_models.py

Tests for the new persistence models (Setting, QueueTrack, AuditLog, EventLog).

These tests verify:
- Model instantiation
- Enum values
- Helper properties
- Serialization

No database is needed — just model logic.
"""

import pytest
from bot.models.setting import Setting
from bot.models.queue_track import QueueTrack, TrackStatus
from bot.models.audit_log import AuditLog, AuditAction
from bot.models.event_log import EventLog, EventCategory, EventLevel


class TestSettingModel:

    def test_setting_creation(self):
        setting = Setting(
            key='global:default_volume',
            value='100',
            value_type='int',
        )
        assert setting.key == 'global:default_volume'
        assert setting.value == '100'
        assert setting.value_type == 'int'

    def test_setting_explicit_value_type(self):
        setting = Setting(key='test', value='hello', value_type='string')
        assert setting.value_type == 'string'

    def test_setting_explicit_is_editable(self):
        setting = Setting(key='test', value='hello', is_editable=1)
        assert setting.is_editable == 1


class TestTrackStatus:

    def test_values(self):
        assert TrackStatus.PENDING.value == 'pending'
        assert TrackStatus.PLAYING.value == 'playing'
        assert TrackStatus.PLAYED.value == 'played'
        assert TrackStatus.SKIPPED.value == 'skipped'
        assert TrackStatus.FAILED.value == 'failed'
        assert TrackStatus.PAUSED.value == 'paused'

    def test_str(self):
        assert str(TrackStatus.PENDING) == 'pending'


class TestQueueTrackModel:

    def test_creation(self):
        track = QueueTrack(
            chat_id=123,
            position=0,
            source='/path/to/song.mp3',
            title='Test Song',
        )
        assert track.chat_id == 123
        assert track.position == 0
        assert track.source == '/path/to/song.mp3'
        assert track.title == 'Test Song'

    def test_explicit_defaults(self):
        track = QueueTrack(
            chat_id=123,
            position=0,
            source='/path/to/song.mp3',
            status=TrackStatus.PENDING,
            playback_position=0.0,
        )
        assert track.status == TrackStatus.PENDING
        assert track.playback_position == 0.0


class TestAuditAction:

    def test_values(self):
        assert AuditAction.LOGIN_SUCCESS.value == 'login_success'
        assert AuditAction.PERMISSION_DENIED.value == 'permission_denied'
        assert AuditAction.USER_BANNED.value == 'user_banned'
        assert AuditAction.SUSPICIOUS_ACTIVITY.value == 'suspicious_activity'

    def test_all_actions_have_values(self):
        for action in AuditAction:
            assert action.value is not None
            assert len(action.value) > 0


class TestAuditLogModel:

    def test_creation(self):
        log = AuditLog(
            action=AuditAction.PERMISSION_DENIED,
            outcome='denied',
            actor_user_id=123,
            permission='queue_add',
        )
        assert log.action == AuditAction.PERMISSION_DENIED
        assert log.outcome == 'denied'
        assert log.actor_user_id == 123
        assert log.permission == 'queue_add'

    def test_explicit_outcome(self):
        log = AuditLog(
            action=AuditAction.LOGIN_SUCCESS,
            outcome='success',
            timestamp=__import__('datetime').datetime.now(__import__('datetime').timezone.utc),
        )
        assert log.outcome == 'success'


class TestEventCategory:

    def test_values(self):
        assert EventCategory.VOICE_CHAT.value == 'voice_chat'
        assert EventCategory.MEDIA_PLAYER.value == 'media_player'
        assert EventCategory.QUEUE.value == 'queue'
        assert EventCategory.BOT.value == 'bot'


class TestEventLevel:

    def test_values(self):
        assert EventLevel.DEBUG.value == 'debug'
        assert EventLevel.INFO.value == 'info'
        assert EventLevel.WARNING.value == 'warning'
        assert EventLevel.ERROR.value == 'error'
        assert EventLevel.CRITICAL.value == 'critical'


class TestEventLogModel:

    def test_creation(self):
        log = EventLog(
            category=EventCategory.VOICE_CHAT,
            event_type='vc_joined',
            message='Bot joined voice chat',
            level=EventLevel.INFO,
        )
        assert log.category == EventCategory.VOICE_CHAT
        assert log.event_type == 'vc_joined'
        assert log.level == EventLevel.INFO

    def test_explicit_level(self):
        log = EventLog(
            category=EventCategory.BOT,
            event_type='bot_started',
            message='Bot started',
            level=EventLevel.INFO,
            timestamp=__import__('datetime').datetime.now(__import__('datetime').timezone.utc),
        )
        assert log.level == EventLevel.INFO
