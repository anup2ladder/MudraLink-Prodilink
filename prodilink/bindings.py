"""Unified gesture binding configuration for Prodilink.

Bindings map GestureType names to actions (keystrokes, HID keys, commands).
Replaces the ad-hoc gesture_config dict in server.py.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

from .protocol import GestureType

VALID_ACTION_TYPES = {"keystroke", "hid_key", "command", "none"}


@dataclass
class GestureBinding:
    """A single gesture-to-action binding."""
    gesture: str
    action_type: str
    value: str


@dataclass
class BindingConfig:
    """Collection of gesture bindings with validation and persistence."""
    bindings: dict[str, GestureBinding]

    def validate(self) -> list[str]:
        """Validate all bindings. Returns list of error messages (empty = valid)."""
        errors = []
        valid_gestures = set(GestureType.__members__.keys())
        for name, binding in self.bindings.items():
            if name not in valid_gestures:
                errors.append(f"Unknown gesture: {name}")
            if binding.action_type not in VALID_ACTION_TYPES:
                errors.append(f"Unknown action type: {binding.action_type} for {name}")
        return errors

    def to_dict(self) -> dict:
        """Serialize to a plain dict suitable for JSON."""
        return {
            "bindings": {
                name: asdict(binding)
                for name, binding in self.bindings.items()
            }
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BindingConfig":
        """Deserialize from a plain dict."""
        bindings = {}
        for name, b in data.get("bindings", {}).items():
            bindings[name] = GestureBinding(
                gesture=b.get("gesture", name),
                action_type=b.get("action_type", "none"),
                value=b.get("value", ""),
            )
        return cls(bindings=bindings)

    @classmethod
    def load(cls, path: Path) -> "BindingConfig":
        """Load config from a JSON file. Returns empty config if file doesn't exist."""
        if not path.exists():
            return cls(bindings={})
        data = json.loads(path.read_text())
        return cls.from_dict(data)

    def save(self, path: Path) -> None:
        """Save config to a JSON file."""
        path.write_text(json.dumps(self.to_dict(), indent=2))
