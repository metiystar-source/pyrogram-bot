"""
test_types.py

Tests for queue type definitions and enums.
"""

import pytest
from bot.services.queue.types import (
    LoopMode,
    QueueState,
    ShuffleMode,
    DEFAULT_MAX_QUEUE_SIZE,
    DEFAULT_VOLUME,
    MIN_VOLUME,
    MAX_VOLUME,
)


class TestLoopMode:

    def test_values(self):
        assert LoopMode.NONE.value == 'none'
        assert LoopMode.ALL.value == 'all'
        assert LoopMode.SINGLE.value == 'single'

    def test_next_cycles_correctly(self):
        assert LoopMode.NONE.next() == LoopMode.ALL
        assert LoopMode.ALL.next() == LoopMode.SINGLE
        assert LoopMode.SINGLE.next() == LoopMode.NONE

    def test_label_fa(self):
        assert 'خاموش' in LoopMode.NONE.label_fa
        assert 'همه' in LoopMode.ALL.label_fa
        assert 'این' in LoopMode.SINGLE.label_fa


class TestQueueState:

    def test_values(self):
        assert QueueState.IDLE.value == 'idle'
        assert QueueState.PLAYING.value == 'playing'
        assert QueueState.PAUSED.value == 'paused'

    def test_label_fa(self):
        assert 'متوقف' in QueueState.IDLE.label_fa
        assert 'پخش' in QueueState.PLAYING.label_fa
        assert 'موقف' in QueueState.PAUSED.label_fa or 'متوقف' in QueueState.PAUSED.label_fa


class TestShuffleMode:

    def test_values(self):
        assert ShuffleMode.OFF.value == 'off'
        assert ShuffleMode.ON.value == 'on'

    def test_toggle(self):
        assert ShuffleMode.OFF.toggle() == ShuffleMode.ON
        assert ShuffleMode.ON.toggle() == ShuffleMode.OFF

    def test_label_fa(self):
        assert 'روشن' in ShuffleMode.ON.label_fa
        assert 'خاموش' in ShuffleMode.OFF.label_fa


class TestConstants:

    def test_defaults(self):
        assert DEFAULT_MAX_QUEUE_SIZE == 100
        assert DEFAULT_VOLUME == 100
        assert MIN_VOLUME == 0
        assert MAX_VOLUME == 200
