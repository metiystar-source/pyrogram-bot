"""
reconnection.py

Reconnection strategy with exponential backoff and jitter.

Features:
- Exponential backoff: 1s, 2s, 4s, 8s, 16s, 32s, 60s (capped)
- Random jitter: ±25% of the delay to avoid thundering herd
- Max attempts before giving up (configurable)
- Tracks total time spent reconnection

SOLID:
- Single Responsibility: only computes reconnection delays
- Open/Closed: strategy can be swapped without modifying the Manager
"""

import asyncio
import random
from dataclasses import dataclass
from typing import Optional


@dataclass
class ReconnectionConfig:
    """Configuration for reconnection behavior."""

    max_attempts: int = 5
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 60.0
    multiplier: float = 2.0
    jitter_factor: float = 0.25  # ±25% of delay
    backoff_after_failure: bool = True


@dataclass
class ReconnectionAttempt:
    """Result of a single reconnection attempt."""

    attempt_number: int
    delay_seconds: float
    success: bool
    error: Optional[str] = None


class ReconnectionStrategy:
    """
    Computes delays for reconnection attempts with exponential backoff.

    Usage:
        strategy = ReconnectionStrategy(config)
        for attempt_num, delay in strategy:
            await asyncio.sleep(delay)
            success = await try_reconnect()
            if success:
                break
    """

    def __init__(self, config: Optional[ReconnectionConfig] = None) -> None:
        self.config = config or ReconnectionConfig()
        self._current_attempt = 0
        self._total_delay = 0.0

    def __iter__(self) -> 'ReconnectionStrategy':
        return self

    def __next__(self) -> tuple[int, float]:
        """Return (attempt_number, delay_seconds) for the next attempt."""
        if self._current_attempt >= self.config.max_attempts:
            raise StopIteration

        self._current_attempt += 1
        delay = self._compute_delay(self._current_attempt)
        self._total_delay += delay
        return self._current_attempt, delay

    def _compute_delay(self, attempt: int) -> float:
        """
        Compute the delay for the given attempt number.

        delay = min(initial * multiplier^(attempt-1), max_delay)
        Then apply jitter: delay * (1 ± jitter_factor)
        """
        # Exponential part
        exponent = attempt - 1
        raw_delay = self.config.initial_delay_seconds * (self.config.multiplier ** exponent)

        # Cap at max_delay
        delay = min(raw_delay, self.config.max_delay_seconds)

        # Apply jitter
        jitter = delay * self.config.jitter_factor
        delay = delay + random.uniform(-jitter, jitter)

        # Ensure positive
        return max(0.1, delay)

    async def wait(self, attempt: int) -> None:
        """Async wait for the delay corresponding to the given attempt."""
        delay = self._compute_delay(attempt)
        await asyncio.sleep(delay)

    def reset(self) -> None:
        """Reset the strategy for a new reconnection cycle."""
        self._current_attempt = 0
        self._total_delay = 0.0

    @property
    def current_attempt(self) -> int:
        return self._current_attempt

    @property
    def total_delay(self) -> float:
        return self._total_delay

    @property
    def has_attempts_left(self) -> bool:
        return self._current_attempt < self.config.max_attempts

    def get_upcoming_delays(self) -> list[float]:
        """
        Get a preview of all upcoming delays (without waiting).

        Useful for logging: "Will retry in 1s, 2s, 4s, 8s, 16s..."
        """
        delays = []
        for attempt in range(1, self.config.max_attempts + 1):
            delays.append(self._compute_delay(attempt))
        return delays
