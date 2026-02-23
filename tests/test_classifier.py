"""Tests for prodilink.classifier - PinchDirectionClassifier."""
import time
import pytest
from prodilink.classifier import PinchDirectionClassifier, ClassifierConfig
from prodilink.protocol import GestureType, IMUSample


def _sample(ax=0.0, ay=0.0, az=0.0, gx=0.0, gy=0.0, gz=0.0):
    return IMUSample(ax=ax, ay=ay, az=az, gx=gx, gy=gy, gz=gz)


class TestClassifierConfig:
    def test_defaults(self):
        cfg = ClassifierConfig()
        assert cfg.window_ms == 300.0
        assert cfg.lateral_threshold == 1500.0
        assert cfg.vertical_threshold == 1500.0
        assert cfg.roll_threshold == 2000.0

    def test_custom_values(self):
        cfg = ClassifierConfig(window_ms=500, lateral_threshold=1000)
        assert cfg.window_ms == 500
        assert cfg.lateral_threshold == 1000


class TestPassthrough:
    """Non-pinch gestures must pass through unchanged."""

    def test_tap_passthrough(self):
        c = PinchDirectionClassifier()
        assert c.classify(GestureType.TAP) == GestureType.TAP

    def test_double_tap_passthrough(self):
        c = PinchDirectionClassifier()
        assert c.classify(GestureType.DOUBLE_TAP) == GestureType.DOUBLE_TAP

    def test_twist_passthrough(self):
        c = PinchDirectionClassifier()
        assert c.classify(GestureType.TWIST) == GestureType.TWIST

    def test_right_pinch_passthrough(self):
        """RIGHT_PINCH from firmware (if ever sent) passes through."""
        c = PinchDirectionClassifier()
        assert c.classify(GestureType.RIGHT_PINCH) == GestureType.RIGHT_PINCH


class TestLeftPinchNoData:
    """LEFT_PINCH with no IMU data stays as LEFT_PINCH."""

    def test_empty_buffer(self):
        c = PinchDirectionClassifier()
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.LEFT_PINCH


class TestLateralClassification:
    def test_right_pinch(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=2000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.RIGHT_PINCH

    def test_left_pinch_stays(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=-2000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.LEFT_PINCH

    def test_below_threshold_stays_left(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=500), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.LEFT_PINCH


class TestVerticalClassification:
    def test_up_pinch(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ay=2000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.UP_PINCH

    def test_down_pinch(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ay=-2000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.DOWN_PINCH


class TestRollClassification:
    def test_roll_right(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(gz=3000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.PINCH_ROLL_RIGHT

    def test_roll_left(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(gz=-3000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.PINCH_ROLL_LEFT


class TestRollPriority:
    """Roll should take priority over lateral/vertical."""

    def test_roll_beats_lateral(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=2000, gz=3000), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.PINCH_ROLL_RIGHT


class TestWindowExpiry:
    def test_old_samples_ignored(self):
        c = PinchDirectionClassifier(ClassifierConfig(window_ms=100))
        now = time.monotonic()
        # Old samples: strong right signal, but outside window
        for i in range(10):
            c.add_sample(_sample(ax=5000), timestamp=now - 1.0 + i * 0.01)
        # No recent samples -> stays LEFT_PINCH
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.LEFT_PINCH


class TestClear:
    def test_clear_empties_buffer(self):
        c = PinchDirectionClassifier()
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=5000), timestamp=now - 0.05 + i * 0.005)
        c.clear()
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.LEFT_PINCH


class TestCustomConfig:
    def test_lower_threshold_triggers_easier(self):
        cfg = ClassifierConfig(lateral_threshold=500)
        c = PinchDirectionClassifier(cfg)
        now = time.monotonic()
        for i in range(10):
            c.add_sample(_sample(ax=600), timestamp=now - 0.1 + i * 0.01)
        assert c.classify(GestureType.LEFT_PINCH) == GestureType.RIGHT_PINCH

    def test_config_accessible(self):
        cfg = ClassifierConfig(window_ms=500)
        c = PinchDirectionClassifier(cfg)
        assert c.config.window_ms == 500
