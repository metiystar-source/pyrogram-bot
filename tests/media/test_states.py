"""
test_states.py

Tests for the media player state machine.
"""

import pytest
from bot.services.media.states import (
    MediaPlayerState,
    can_transition,
    is_active_state,
    is_playback_state,
    get_state_label,
    ALLOWED_TRANSITIONS,
)


class TestMediaPlayerState:

    def test_state_values(self):
        assert MediaPlayerState.IDLE.value == 'idle'
        assert MediaPlayerState.PLAYING.value == 'playing'
        assert MediaPlayerState.PAUSED.value == 'paused'
        assert MediaPlayerState.STOPPING.value == 'stopping'


class TestStateTransitions:

    def test_idle_to_loading_allowed(self):
        assert can_transition(MediaPlayerState.IDLE, MediaPlayerState.LOADING)

    def test_loading_to_playing_allowed(self):
        assert can_transition(MediaPlayerState.LOADING, MediaPlayerState.PLAYING)

    def test_playing_to_paused_allowed(self):
        assert can_transition(MediaPlayerState.PLAYING, MediaPlayerState.PAUSED)

    def test_paused_to_playing_allowed(self):
        assert can_transition(MediaPlayerState.PAUSED, MediaPlayerState.PLAYING)

    def test_playing_to_stopping_allowed(self):
        assert can_transition(MediaPlayerState.PLAYING, MediaPlayerState.STOPPING)

    def test_paused_to_stopping_allowed(self):
        assert can_transition(MediaPlayerState.PAUSED, MediaPlayerState.STOPPING)

    def test_stopping_to_idle_allowed(self):
        assert can_transition(MediaPlayerState.STOPPING, MediaPlayerState.IDLE)

    def test_idle_to_playing_forbidden(self):
        assert not can_transition(MediaPlayerState.IDLE, MediaPlayerState.PLAYING)

    def test_playing_to_loading_forbidden(self):
        assert not can_transition(MediaPlayerState.PLAYING, MediaPlayerState.LOADING)


class TestStateHelpers:

    def test_is_active_state_playing(self):
        assert is_active_state(MediaPlayerState.PLAYING)

    def test_is_active_state_loading(self):
        assert is_active_state(MediaPlayerState.LOADING)

    def test_is_active_state_idle(self):
        assert not is_active_state(MediaPlayerState.IDLE)

    def test_is_playback_state_playing(self):
        assert is_playback_state(MediaPlayerState.PLAYING)

    def test_is_playback_state_paused(self):
        assert is_playback_state(MediaPlayerState.PAUSED)

    def test_is_playback_state_idle(self):
        assert not is_playback_state(MediaPlayerState.IDLE)


class TestStateLabels:

    def test_get_state_label_idle(self):
        label = get_state_label(MediaPlayerState.IDLE)
        assert 'پخش' in label

    def test_get_state_label_playing(self):
        label = get_state_label(MediaPlayerState.PLAYING)
        assert 'پخش' in label

    def test_all_states_have_labels(self):
        for state in MediaPlayerState:
            label = get_state_label(state)
            assert label is not None
            assert len(label) > 0
