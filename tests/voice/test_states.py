"""
test_states.py

Tests for the voice chat state machine.
"""

import pytest
from bot.services.voice.states import (
    VoiceChatState,
    can_transition,
    is_active_state,
    is_terminal_state,
    get_state_label,
    ALLOWED_TRANSITIONS,
)


class TestVoiceChatState:

    def test_state_values(self):
        assert VoiceChatState.IDLE.value == 'idle'
        assert VoiceChatState.CONNECTING.value == 'connecting'
        assert VoiceChatState.CONNECTED.value == 'connected'
        assert VoiceChatState.RECONNECTING.value == 'reconnecting'
        assert VoiceChatState.DISCONNECTING.value == 'disconnecting'
        assert VoiceChatState.ERROR.value == 'error'

    def test_state_str(self):
        assert str(VoiceChatState.IDLE) == 'idle'


class TestStateTransitions:

    def test_idle_to_connecting_allowed(self):
        assert can_transition(VoiceChatState.IDLE, VoiceChatState.CONNECTING) is True

    def test_connecting_to_connected_allowed(self):
        assert can_transition(VoiceChatState.CONNECTING, VoiceChatState.CONNECTED) is True

    def test_connected_to_reconnecting_allowed(self):
        assert can_transition(VoiceChatState.CONNECTED, VoiceChatState.RECONNECTING) is True

    def test_connected_to_disconnecting_allowed(self):
        assert can_transition(VoiceChatState.CONNECTED, VoiceChatState.DISCONNECTING) is True

    def test_reconnecting_to_connected_allowed(self):
        assert can_transition(VoiceChatState.RECONNECTING, VoiceChatState.CONNECTED) is True

    def test_disconnecting_to_idle_allowed(self):
        assert can_transition(VoiceChatState.DISCONNECTING, VoiceChatState.IDLE) is True

    def test_idle_to_connected_forbidden(self):
        """Can't jump directly from IDLE to CONNECTED."""
        assert can_transition(VoiceChatState.IDLE, VoiceChatState.CONNECTED) is False

    def test_connected_to_idle_forbidden(self):
        """Can't jump directly from CONNECTED to IDLE (must go through DISCONNECTING)."""
        assert can_transition(VoiceChatState.CONNECTED, VoiceChatState.IDLE) is False

    def test_error_to_connecting_allowed(self):
        """Recovery from ERROR is allowed."""
        assert can_transition(VoiceChatState.ERROR, VoiceChatState.CONNECTING) is True


class TestStateHelpers:

    def test_is_active_state_for_connected(self):
        assert is_active_state(VoiceChatState.CONNECTED) is True

    def test_is_active_state_for_connecting(self):
        assert is_active_state(VoiceChatState.CONNECTING) is True

    def test_is_active_state_for_reconnecting(self):
        assert is_active_state(VoiceChatState.RECONNECTING) is True

    def test_is_active_state_for_idle(self):
        assert is_active_state(VoiceChatState.IDLE) is False

    def test_is_active_state_for_error(self):
        assert is_active_state(VoiceChatState.ERROR) is False

    def test_is_terminal_state_for_idle(self):
        assert is_terminal_state(VoiceChatState.IDLE) is True

    def test_is_terminal_state_for_error(self):
        assert is_terminal_state(VoiceChatState.ERROR) is True

    def test_is_terminal_state_for_connected(self):
        assert is_terminal_state(VoiceChatState.CONNECTED) is False


class TestStateLabels:

    def test_get_state_label_idle(self):
        label = get_state_label(VoiceChatState.IDLE)
        assert 'غیرفعال' in label

    def test_get_state_label_connected(self):
        label = get_state_label(VoiceChatState.CONNECTED)
        assert 'متصل' in label

    def test_get_state_label_error(self):
        label = get_state_label(VoiceChatState.ERROR)
        assert 'خطا' in label

    def test_all_states_have_labels(self):
        for state in VoiceChatState:
            label = get_state_label(state)
            assert label is not None
            assert len(label) > 0


class TestAllowedTransitions:

    def test_all_states_have_transitions(self):
        for state in VoiceChatState:
            assert state in ALLOWED_TRANSITIONS

    def test_idle_can_only_connect(self):
        """IDLE should only transition to CONNECTING."""
        allowed = ALLOWED_TRANSITIONS[VoiceChatState.IDLE]
        assert VoiceChatState.CONNECTING in allowed
        assert len(allowed) == 1
