"""
test_reconnection.py

Tests for the reconnection strategy with exponential backoff.
"""

import pytest
from bot.services.voice.reconnection import (
    ReconnectionConfig,
    ReconnectionStrategy,
)


class TestReconnectionConfig:

    def test_default_config(self):
        config = ReconnectionConfig()
        assert config.max_attempts == 5
        assert config.initial_delay_seconds == 1.0
        assert config.max_delay_seconds == 60.0
        assert config.multiplier == 2.0
        assert config.jitter_factor == 0.25

    def test_custom_config(self):
        config = ReconnectionConfig(
            max_attempts=3,
            initial_delay_seconds=2.0,
            max_delay_seconds=30.0,
            multiplier=3.0,
        )
        assert config.max_attempts == 3
        assert config.initial_delay_seconds == 2.0
        assert config.max_delay_seconds == 30.0
        assert config.multiplier == 3.0


class TestReconnectionStrategy:

    def test_strategy_yields_correct_number_of_attempts(self):
        config = ReconnectionConfig(max_attempts=3)
        strategy = ReconnectionStrategy(config)

        attempts = list(strategy)
        assert len(attempts) == 3

    def test_strategy_attempt_numbers_are_sequential(self):
        config = ReconnectionConfig(max_attempts=4)
        strategy = ReconnectionStrategy(config)

        attempts = list(strategy)
        attempt_numbers = [a[0] for a in attempts]
        assert attempt_numbers == [1, 2, 3, 4]

    def test_strategy_delays_are_increasing(self):
        """Without jitter, delays should increase exponentially."""
        config = ReconnectionConfig(
            max_attempts=4,
            initial_delay_seconds=1.0,
            multiplier=2.0,
            jitter_factor=0.0,  # No jitter for predictable test
        )
        strategy = ReconnectionStrategy(config)

        delays = [a[1] for a in strategy]
        assert delays[0] == 1.0
        assert delays[1] == 2.0
        assert delays[2] == 4.0
        assert delays[3] == 8.0

    def test_strategy_caps_at_max_delay(self):
        config = ReconnectionConfig(
            max_attempts=10,
            initial_delay_seconds=1.0,
            max_delay_seconds=10.0,
            multiplier=2.0,
            jitter_factor=0.0,
        )
        strategy = ReconnectionStrategy(config)

        delays = [a[1] for a in strategy]
        # After enough attempts, all delays should be capped at max_delay
        for delay in delays[4:]:  # from attempt 5 onwards
            assert delay == 10.0

    def test_strategy_with_jitter(self):
        """With jitter, delays should vary but stay within ±25% of base."""
        config = ReconnectionConfig(
            max_attempts=10,
            initial_delay_seconds=10.0,
            multiplier=1.0,  # Same base delay every time
            jitter_factor=0.25,
        )
        strategy = ReconnectionStrategy(config)

        delays = [a[1] for a in strategy]
        unique_delays = set(delays)

        # With jitter, we should see some variation
        assert len(unique_delays) > 1

        # All delays should be within ±25% of 10.0
        for delay in delays:
            assert 7.5 <= delay <= 12.5

    def test_strategy_reset(self):
        config = ReconnectionConfig(max_attempts=3)
        strategy = ReconnectionStrategy(config)

        list(strategy)
        assert strategy.current_attempt == 3

        strategy.reset()
        assert strategy.current_attempt == 0
        assert strategy.has_attempts_left is True

    def test_strategy_has_attempts_left(self):
        config = ReconnectionConfig(max_attempts=2)
        strategy = ReconnectionStrategy(config)

        assert strategy.has_attempts_left is True

        next(strategy)
        assert strategy.has_attempts_left is True

        next(strategy)
        assert strategy.has_attempts_left is False

    def test_strategy_get_upcoming_delays(self):
        config = ReconnectionConfig(
            max_attempts=3,
            jitter_factor=0.0,
            initial_delay_seconds=1.0,
            multiplier=2.0,
        )
        strategy = ReconnectionStrategy(config)

        delays = strategy.get_upcoming_delays()
        assert len(delays) == 3
        assert delays[0] == 1.0
        assert delays[1] == 2.0
        assert delays[2] == 4.0

    def test_strategy_total_delay_tracking(self):
        config = ReconnectionConfig(
            max_attempts=3,
            jitter_factor=0.0,
            initial_delay_seconds=1.0,
            multiplier=2.0,
        )
        strategy = ReconnectionStrategy(config)

        list(strategy)
        # 1.0 + 2.0 + 4.0 = 7.0
        assert strategy.total_delay == 7.0

    @pytest.mark.asyncio
    async def test_strategy_wait(self):
        """Test that wait() actually sleeps."""
        import time

        config = ReconnectionConfig(
            initial_delay_seconds=0.1,
            jitter_factor=0.0,
        )
        strategy = ReconnectionStrategy(config)

        start = time.monotonic()
        await strategy.wait(1)
        elapsed = time.monotonic() - start

        # Should have waited at least 0.1 seconds
        assert elapsed >= 0.1
        assert elapsed < 0.5  # But not too long
