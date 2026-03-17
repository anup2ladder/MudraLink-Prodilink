"""Pinch direction classifier for Mudra Link.

The firmware detects "pinch" but sends ALL directional pinches as LEFT_PINCH
(0x04). This module classifies the actual direction using IMU data collected
in a window before the pinch event.

Algorithm: threshold-based on accelerometer (lateral/vertical) and gyroscope
(roll) averages over a configurable time window.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import time

from .protocol import GestureType, IMUSample


@dataclass
class ClassifierConfig:
    """Tunable thresholds for pinch direction classification."""
    window_ms: float = 300.0
    lateral_threshold: float = 1500.0
    vertical_threshold: float = 1500.0
    roll_threshold: float = 2000.0


# Gestures that are directional pinch candidates (firmware sends as LEFT_PINCH)
_PINCH_GESTURES = {
    GestureType.LEFT_PINCH,
}


class PinchDirectionClassifier:
    """Classifies LEFT_PINCH into directional variants using IMU data.

    Feed IMU samples via add_sample(), then call classify() when a gesture
    arrives. Non-pinch gestures pass through unchanged.
    """

    def __init__(self, config: ClassifierConfig | None = None):
        self._config = config or ClassifierConfig()
        self._buffer: deque[tuple[float, IMUSample]] = deque()

    @property
    def config(self) -> ClassifierConfig:
        return self._config

    def add_sample(self, sample: IMUSample, timestamp: float | None = None):
        """Add an IMU sample to the ring buffer."""
        ts = timestamp if timestamp is not None else time.monotonic()
        self._buffer.append((ts, sample))
        self._prune(ts)

    def classify(self, gesture: GestureType) -> GestureType:
        """Classify a gesture, reclassifying LEFT_PINCH if possible.

        Non-pinch gestures pass through unchanged.
        """
        if gesture not in _PINCH_GESTURES:
            return gesture

        now = time.monotonic()
        window = self._get_window(now)

        if not window:
            return gesture

        # Average accelerometer and gyroscope over window
        n = len(window)
        avg_ax = sum(s.ax for _, s in window) / n
        avg_ay = sum(s.ay for _, s in window) / n
        avg_gz = sum(s.gz for _, s in window) / n

        cfg = self._config

        # Check roll first (gyroscope Z-axis)
        if abs(avg_gz) >= cfg.roll_threshold:
            if avg_gz > 0:
                return GestureType.PINCH_ROLL_RIGHT
            return GestureType.PINCH_ROLL_LEFT

        # Check lateral (accelerometer X-axis)
        if abs(avg_ax) >= cfg.lateral_threshold:
            if avg_ax > 0:
                return GestureType.RIGHT_PINCH
            return GestureType.LEFT_PINCH

        # Check vertical (accelerometer Y-axis)
        if abs(avg_ay) >= cfg.vertical_threshold:
            if avg_ay > 0:
                return GestureType.UP_PINCH
            return GestureType.DOWN_PINCH

        # Below all thresholds - keep as LEFT_PINCH (generic pinch)
        return GestureType.LEFT_PINCH

    def clear(self):
        """Clear the sample buffer."""
        self._buffer.clear()

    def _get_window(self, now: float) -> list[tuple[float, IMUSample]]:
        """Get samples within the classification window."""
        cutoff = now - (self._config.window_ms / 1000.0)
        return [(ts, s) for ts, s in self._buffer if ts >= cutoff]

    def _prune(self, now: float):
        """Remove samples older than 2x the window (keep some history)."""
        cutoff = now - (self._config.window_ms * 2 / 1000.0)
        while self._buffer and self._buffer[0][0] < cutoff:
            self._buffer.popleft()
