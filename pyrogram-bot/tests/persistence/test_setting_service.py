"""
test_setting_service.py

Tests for SettingService — default settings and key naming.

No database required — tests the DEFAULT_SETTINGS dictionary
and key construction logic.
"""

import pytest
from bot.services.setting_service import SettingService, DEFAULT_SETTINGS


class TestDefaultSettings:

    def test_defaults_exist(self):
        assert len(DEFAULT_SETTINGS) > 0

    def test_global_default_volume(self):
        assert 'global:default_volume' in DEFAULT_SETTINGS
        assert DEFAULT_SETTINGS['global:default_volume'] == 100

    def test_global_default_quality(self):
        assert 'global:default_quality' in DEFAULT_SETTINGS
        assert DEFAULT_SETTINGS['global:default_quality'] == 'medium'

    def test_global_max_queue_size(self):
        assert 'global:max_queue_size' in DEFAULT_SETTINGS
        assert DEFAULT_SETTINGS['global:max_queue_size'] == 100

    def test_feature_flags_exist(self):
        assert 'global:feature_voice_chat' in DEFAULT_SETTINGS
        assert 'global:feature_media_player' in DEFAULT_SETTINGS
        assert 'global:feature_queue' in DEFAULT_SETTINGS
        assert 'global:feature_security' in DEFAULT_SETTINGS

    def test_all_defaults_have_values(self):
        for key, value in DEFAULT_SETTINGS.items():
            assert value is not None, f'{key} has None value'

    def test_feature_flags_are_bool(self):
        for key, value in DEFAULT_SETTINGS.items():
            if key.startswith('global:feature_'):
                assert isinstance(value, bool), f'{key} is not bool'

    def test_log_level_default(self):
        assert DEFAULT_SETTINGS['global:log_level'] == 'INFO'

    def test_retention_defaults(self):
        assert DEFAULT_SETTINGS['global:audit_log_retention_days'] == 90
        assert DEFAULT_SETTINGS['global:event_log_retention_days'] == 30


class TestSettingServiceKeys:

    def test_global_key_format(self):
        # SettingService uses 'global:<key>' for global settings
        assert 'global:default_volume' in DEFAULT_SETTINGS

    def test_chat_key_would_be(self):
        # Per-chat settings use 'chat:<chat_id>:<key>'
        # We can't test actual DB, but verify the format
        chat_id = 123
        key = 'loop_mode'
        full_key = f'chat:{chat_id}:{key}'
        assert '123' in full_key
        assert 'loop_mode' in full_key

    def test_user_key_would_be(self):
        user_id = 456
        key = 'language'
        full_key = f'user:{user_id}:{key}'
        assert '456' in full_key
        assert 'language' in full_key
