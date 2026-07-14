"""
test_volume_control.py

Tests for VolumeControl.
"""

import pytest
from bot.services.queue.volume_control import VolumeControl
from bot.services.queue.exceptions import InvalidVolumeError
from bot.services.queue.types import DEFAULT_VOLUME, MAX_VOLUME, MIN_VOLUME


class TestVolumeControl:

    def test_default_volume(self):
        vc = VolumeControl()
        assert vc.volume == DEFAULT_VOLUME
        assert vc.is_muted is False

    def test_custom_initial_volume(self):
        vc = VolumeControl(150)
        assert vc.volume == 150

    def test_set_volume(self):
        vc = VolumeControl()
        vc.set(75)
        assert vc.volume == 75

    def test_set_volume_max(self):
        vc = VolumeControl()
        vc.set(MAX_VOLUME)
        assert vc.volume == 200

    def test_set_volume_min(self):
        vc = VolumeControl()
        vc.set(MIN_VOLUME)
        assert vc.volume == 0
        assert vc.is_muted is True

    def test_set_volume_too_high_raises(self):
        vc = VolumeControl()
        with pytest.raises(InvalidVolumeError):
            vc.set(201)

    def test_set_volume_negative_raises(self):
        vc = VolumeControl()
        with pytest.raises(InvalidVolumeError):
            vc.set(-1)

    def test_increase(self):
        vc = VolumeControl(50)
        vc.increase(10)
        assert vc.volume == 60

    def test_increase_capped_at_max(self):
        vc = VolumeControl(195)
        vc.increase(10)
        assert vc.volume == 200

    def test_decrease(self):
        vc = VolumeControl(50)
        vc.decrease(10)
        assert vc.volume == 40

    def test_decrease_floored_at_zero(self):
        vc = VolumeControl(5)
        vc.decrease(10)
        assert vc.volume == 0

    def test_mute(self):
        vc = VolumeControl(75)
        vc.mute()
        assert vc.is_muted is True
        assert vc.volume == 0

    def test_unmute_restores_previous(self):
        vc = VolumeControl(75)
        vc.mute()
        vc.unmute()
        assert vc.volume == 75
        assert vc.is_muted is False

    def test_unmute_without_previous_defaults_to_100(self):
        vc = VolumeControl(0)  # Start muted without previous
        vc.unmute()
        assert vc.volume == 100

    def test_toggle_mute(self):
        vc = VolumeControl(50)
        vc.toggle_mute()
        assert vc.is_muted is True
        vc.toggle_mute()
        assert vc.is_muted is False
        assert vc.volume == 50

    def test_ffmpeg_filter(self):
        vc = VolumeControl(100)
        assert vc.ffmpeg_filter == 'volume=1.00'

    def test_ffmpeg_filter_half(self):
        vc = VolumeControl(50)
        assert vc.ffmpeg_filter == 'volume=0.50'

    def test_ffmpeg_filter_double(self):
        vc = VolumeControl(200)
        assert vc.ffmpeg_filter == 'volume=2.00'

    def test_ffmpeg_filter_muted(self):
        vc = VolumeControl(0)
        assert vc.ffmpeg_filter == 'volume=0.00'

    def test_to_dict(self):
        vc = VolumeControl(75)
        d = vc.to_dict()
        assert d['volume'] == 75
        assert d['is_muted'] is False
        assert 'ffmpeg_filter' in d

    def test_set_clears_previous_volume(self):
        """After explicitly setting volume, previous_volume should be cleared."""
        vc = VolumeControl(50)
        vc.mute()  # previous_volume = 50
        vc.set(80)  # Explicitly set
        assert vc._previous_volume is None
