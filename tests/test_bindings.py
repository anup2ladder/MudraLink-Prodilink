"""Tests for prodilink.bindings - gesture binding configuration."""
import json
import pytest
from pathlib import Path
from prodilink.bindings import GestureBinding, BindingConfig


class TestGestureBinding:
    def test_create_keystroke_binding(self):
        b = GestureBinding(gesture="TAP", action_type="keystroke", value="space")
        assert b.gesture == "TAP"
        assert b.action_type == "keystroke"
        assert b.value == "space"

    def test_create_hid_binding(self):
        b = GestureBinding(gesture="DOUBLE_TAP", action_type="hid_key", value="0x28")
        assert b.action_type == "hid_key"

    def test_create_none_binding(self):
        b = GestureBinding(gesture="TAP", action_type="none", value="")
        assert b.action_type == "none"


class TestBindingConfig:
    def test_empty_config(self):
        config = BindingConfig(bindings={})
        assert config.bindings == {}

    def test_validate_valid_gestures(self):
        config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "keystroke", "space"),
            "DOUBLE_TAP": GestureBinding("DOUBLE_TAP", "keystroke", "enter"),
        })
        errors = config.validate()
        assert errors == []

    def test_validate_invalid_gesture_name(self):
        config = BindingConfig(bindings={
            "INVALID_GESTURE": GestureBinding("INVALID_GESTURE", "keystroke", "space"),
        })
        errors = config.validate()
        assert len(errors) >= 1
        assert "INVALID_GESTURE" in errors[0]

    def test_validate_invalid_action_type(self):
        config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "bad_type", "x"),
        })
        errors = config.validate()
        assert any("bad_type" in e for e in errors)

    def test_round_trip_serialization(self):
        config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "keystroke", "space"),
            "TWIST": GestureBinding("TWIST", "command", "echo hi"),
        })
        d = config.to_dict()
        restored = BindingConfig.from_dict(d)
        assert restored.bindings["TAP"].value == "space"
        assert restored.bindings["TWIST"].action_type == "command"

    def test_save_and_load(self, tmp_path):
        config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "keystroke", "space"),
        })
        path = tmp_path / "test_config.json"
        config.save(path)
        loaded = BindingConfig.load(path)
        assert loaded.bindings["TAP"].value == "space"

    def test_load_nonexistent_returns_empty(self, tmp_path):
        path = tmp_path / "nonexistent.json"
        config = BindingConfig.load(path)
        assert config.bindings == {}
