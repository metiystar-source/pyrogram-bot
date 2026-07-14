"""
test_shuffle_engine.py

Tests for the ShuffleEngine (Fisher-Yates shuffle).
"""

import pytest
from bot.services.queue.shuffle_engine import ShuffleEngine


class TestShuffleEngine:

    def test_initial_state_not_shuffled(self):
        engine = ShuffleEngine()
        assert engine.is_shuffled is False

    def test_set_items_creates_sequential_order(self):
        engine = ShuffleEngine()
        engine.set_items(5)
        assert engine.order == [0, 1, 2, 3, 4]

    def test_shuffle_changes_order(self):
        engine = ShuffleEngine(seed=42)
        engine.set_items(10)
        engine.shuffle()
        assert engine.is_shuffled is True
        # Shuffled order should be different from sequential
        assert engine.order != [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

    def test_shuffle_preserves_all_items(self):
        """Shuffle should not lose or duplicate any items."""
        engine = ShuffleEngine(seed=42)
        engine.set_items(10)
        engine.shuffle()
        assert sorted(engine.order) == list(range(10))

    def test_unshuffle_restores_order(self):
        engine = ShuffleEngine(seed=42)
        engine.set_items(10)
        engine.shuffle()
        engine.unshuffle()
        assert engine.is_shuffled is False
        assert engine.order == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

    def test_toggle_shuffles_and_unshuffles(self):
        engine = ShuffleEngine(seed=42)
        engine.set_items(5)
        assert engine.toggle() is True  # Now shuffled
        assert engine.toggle() is False  # Now unshuffled

    def test_shuffle_preserves_current(self):
        """When preserve_current is set, items before it stay in place."""
        engine = ShuffleEngine(seed=42)
        engine.set_items(10)
        engine.shuffle(preserve_current=3)
        # First 3 items should be 0, 1, 2
        assert engine.order[:3] == [0, 1, 2]

    def test_add_item_appends(self):
        engine = ShuffleEngine()
        engine.set_items(3)
        engine.add_item()
        assert len(engine.order) == 4
        assert engine.order[-1] == 3

    def test_remove_item_adjusts_order(self):
        engine = ShuffleEngine()
        engine.set_items(5)
        # Remove item at original index 2
        engine.remove_item(2)
        assert len(engine.order) == 4
        # Remaining indices should be 0, 1, 3, 4 → adjusted to 0, 1, 2, 3
        assert sorted(engine.order) == [0, 1, 2, 3]

    def test_get_original_index(self):
        engine = ShuffleEngine(seed=42)
        engine.set_items(5)
        engine.shuffle()
        # For each logical position, get_original_index should return
        # a valid original index
        for pos in range(5):
            orig = engine.get_original_index(pos)
            assert 0 <= orig < 5

    def test_get_logical_position(self):
        engine = ShuffleEngine()
        engine.set_items(5)
        # Before shuffle, logical position = original index
        assert engine.get_logical_position(0) == 0
        assert engine.get_logical_position(4) == 4

    def test_get_logical_position_not_found(self):
        engine = ShuffleEngine()
        engine.set_items(3)
        assert engine.get_logical_position(99) == -1

    def test_reset(self):
        engine = ShuffleEngine(seed=42)
        engine.set_items(5)
        engine.shuffle()
        engine.reset()
        assert engine.is_shuffled is False
        assert engine.order == []

    def test_deterministic_with_seed(self):
        """Same seed should produce same shuffle."""
        engine1 = ShuffleEngine(seed=42)
        engine1.set_items(10)
        engine1.shuffle()

        engine2 = ShuffleEngine(seed=42)
        engine2.set_items(10)
        engine2.shuffle()

        assert engine1.order == engine2.order

    def test_add_item_when_shuffled(self):
        """Adding an item when shuffled should include it in the order."""
        engine = ShuffleEngine(seed=42)
        engine.set_items(3)
        engine.shuffle()
        engine.add_item()
        assert len(engine.order) == 4
        assert 3 in engine.order
