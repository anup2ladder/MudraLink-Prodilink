# Prodilink Library Revision Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Fix all confirmed bugs, add missing API methods, and replace three disconnected gesture binding systems with a unified model.

**Architecture:** Surgical fixes to existing modules (protocol, commands, status, ble, device, server, cli) plus two new modules (bindings.py for config model, executor.py for runtime execution). Server integrates the executor into the gesture callback chain. gesture_mapper.py becomes a thin wrapper.

**Tech Stack:** Python 3.10+, asyncio, bleak, websockets, pytest, dataclasses, json

---

### Task 1: Remove RESET_MAPPER_MODE (Critical Bug Fix)

`RESET_MAPPER_MODE` produces identical bytes to `SET_MAPPER_MODE(1)`. It's an RE error — "set keyboard mode" was misidentified as "reset mapper."

**Files:**
- Modify: `prodilink/commands.py:47` (enum), `prodilink/commands.py:138` (COMMAND_BYTES), `prodilink/commands.py:349-352` (builder)
- Modify: `prodilink/device.py:339-341` (reset_mapper method)
- Modify: `prodilink/server.py:251-253` (reset_mapper command)
- Modify: `tests/test_commands.py:7-8` (command count)

**Step 1: Update test for command count**

In `tests/test_commands.py`, change the command count from 53 to 52:

```python
def test_all_53_commands_present(self):
    assert len(COMMAND_BYTES) == 53
```
becomes:
```python
def test_all_commands_present(self):
    assert len(COMMAND_BYTES) == 52
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_commands.py::TestCommandTable::test_all_commands_present -v`
Expected: FAIL (still 53 commands)

**Step 3: Remove RESET_MAPPER_MODE from enum, COMMAND_BYTES, and builder**

In `prodilink/commands.py`:
- Remove `RESET_MAPPER_MODE = 32` from `FirmwareCommand` enum
- Remove `FirmwareCommand.RESET_MAPPER_MODE: bytes([0x9a, 0x01, 0x00]),` from `COMMAND_BYTES`
- Remove the `reset_mapper_mode()` static method (lines 349-352)
- Add comment above `SET_MAPPER_MODE` entry:
```python
    # NOTE: RE extraction found [0x9a, 0x01, 0x00] labeled "RESET_MAPPER_MODE" but
    # this is identical to SET_MAPPER_MODE(mode=1) = keyboard. Likely a misidentified
    # command — "set keyboard mode" was labeled as "reset." Removed to prevent bugs.
    FirmwareCommand.SET_MAPPER_MODE:         bytes([0x9a, 0x00, 0x00]),
```

In `prodilink/device.py`:
- Remove `reset_mapper()` method (lines 339-341)

In `prodilink/server.py`:
- Remove the `if cmd == "reset_mapper":` block (lines 251-253)

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_commands.py -v`
Expected: PASS (52 commands, all enum values have bytes)

**Step 5: Commit**

```bash
git add prodilink/commands.py prodilink/device.py prodilink/server.py tests/test_commands.py
git commit -m "fix: remove RESET_MAPPER_MODE (identical bytes to SET_MAPPER_MODE keyboard)"
```

---

### Task 2: Fix ENTER_TO_DFU_MODE Byte Collision

Both `GET_FIRMWARE_VERSION` and `ENTER_TO_DFU_MODE` map to `[0x01]`. Add warning, don't remove.

**Files:**
- Modify: `prodilink/commands.py:164` (comment), `prodilink/commands.py:362-364` (builder warning)

**Step 1: Write test for DFU collision documentation**

Add to `tests/test_commands.py`:

```python
class TestDFUCollision:
    def test_dfu_and_firmware_version_collision_documented(self):
        """Both map to [0x01] - this test documents the known collision."""
        assert CommandBuilder.enter_dfu() == bytes([0x01])
        assert COMMAND_BYTES[FirmwareCommand.GET_FIRMWARE_VERSION] == bytes([0x01])
```

**Step 2: Run test to verify it passes (collision already exists)**

Run: `pytest tests/test_commands.py::TestDFUCollision -v`
Expected: PASS

**Step 3: Add warning comment and logging**

In `prodilink/commands.py`:
- Add comment on the ENTER_TO_DFU_MODE line:
```python
    # TODO: verify - collides with GET_FIRMWARE_VERSION [0x01], needs device testing
    FirmwareCommand.ENTER_TO_DFU_MODE:       bytes([0x01]),
```
- Update `enter_dfu()` builder:
```python
    @staticmethod
    def enter_dfu() -> bytes:
        """Enter DFU mode. WARNING: byte [0x01] collides with GET_FIRMWARE_VERSION."""
        import logging
        logging.getLogger("prodilink.commands").warning(
            "enter_dfu() sends [0x01] which collides with GET_FIRMWARE_VERSION. "
            "This command is unverified - use with caution."
        )
        return bytes(_cmd(FirmwareCommand.ENTER_TO_DFU_MODE))
```

**Step 4: Run all command tests**

Run: `pytest tests/test_commands.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add prodilink/commands.py tests/test_commands.py
git commit -m "fix: document ENTER_TO_DFU_MODE byte collision with GET_FIRMWARE_VERSION"
```

---

### Task 3: Fix asyncio Deprecations and Thread Safety

Fix `get_event_loop()`, `ensure_future()`, and disconnect thread safety.

**Files:**
- Modify: `prodilink/device.py:372` (get_event_loop to get_running_loop)
- Modify: `prodilink/device.py:44,359-386` (add mapper lock)
- Modify: `prodilink/ble.py:49,117,204-207` (thread-safe disconnect, loop capture)
- Modify: `prodilink/server.py:104-150` (ensure_future to create_task)

**Step 1: Write test for mapper lock concurrency**

Add to `tests/test_device.py`:

```python
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

class TestMapperLock:
    @pytest.mark.asyncio
    async def test_mapper_lock_exists(self):
        """MudraLink should have a _mapper_lock attribute."""
        from bleak.backends.device import BLEDevice
        from prodilink.device import MudraLink
        dev = BLEDevice(address="AA:BB:CC:DD:EE:FF", name="test", details=None)
        ml = MudraLink(dev)
        assert hasattr(ml, '_mapper_lock')
        assert isinstance(ml._mapper_lock, asyncio.Lock)
```

**Step 2: Run test to see it fail**

Run: `pytest tests/test_device.py::TestMapperLock -v`
Expected: FAIL (device doesn't have _mapper_lock yet)

**Step 3: Apply all asyncio fixes**

In `prodilink/device.py`:
- Add `self._mapper_lock = asyncio.Lock()` in `__init__` after `self._mapper_data_future` line
- Replace `get_hid_mapper`:
```python
    async def get_hid_mapper(self, mode: str = "mouse", timeout: float = 3.0) -> bytes:
        """Read the current HID mapper data from device."""
        async with self._mapper_lock:
            loop = asyncio.get_running_loop()
            self._mapper_data_future = loop.create_future()

            if mode == "keyboard":
                await self._write_cmd(CommandBuilder.get_keyboard_hid_mapper())
            else:
                await self._write_cmd(CommandBuilder.get_mouse_hid_mapper())

            try:
                data = await asyncio.wait_for(self._mapper_data_future, timeout)
                return data
            except asyncio.TimeoutError:
                raise TimeoutError(f"No mapper data response within {timeout}s")
            finally:
                self._mapper_data_future = None
```

In `prodilink/ble.py`:
- Add `self._loop: asyncio.AbstractEventLoop | None = None` in `__init__`
- In `connect()`, after `logger.info("BLE connected successfully")` add: `self._loop = asyncio.get_running_loop()`
- Replace `_handle_disconnect`:
```python
    def _handle_disconnect(self, _client):
        logger.info("Device disconnected")
        if self.max_reconnect_attempts > 0 and self._device and not self._reconnecting:
            if self._loop and self._loop.is_running():
                self._loop.call_soon_threadsafe(
                    self._loop.create_task, self._attempt_reconnect()
                )
        elif self._on_disconnect:
            self._on_disconnect()
```

In `prodilink/server.py`:
- Replace all `asyncio.ensure_future(self.broadcast(...))` with `asyncio.create_task(self.broadcast(...))`

**Step 4: Run all tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 5: Commit**

```bash
git add prodilink/device.py prodilink/ble.py prodilink/server.py tests/test_device.py
git commit -m "fix: asyncio deprecations, mapper lock, thread-safe disconnect"
```

---

### Task 4: Fix NavigationDirection Fallback

Wrap raw int from failed enum lookup so downstream `.name` doesn't crash.

**Files:**
- Modify: `prodilink/protocol.py:186-191`
- Test: `tests/test_protocol.py`

**Step 1: Write failing test**

Add to `tests/test_protocol.py`:

```python
class TestNavigationDirectionFallback:
    def test_unknown_direction_has_name(self):
        """Unknown direction values should have a .name property, not crash."""
        event, payload = parse_command_notification(bytes([0x65, 0x0B]))  # 11 = unknown
        assert event == "navigation_direction"
        assert hasattr(payload, 'name')
        assert "UNKNOWN" in payload.name
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_protocol.py::TestNavigationDirectionFallback -v`
Expected: FAIL (payload is raw int 11, has no .name)

**Step 3: Add UnknownDirection wrapper**

In `prodilink/protocol.py`, add after `NavigationDirection` class (after line 74):

```python
class _UnknownDirection:
    """Wrapper for unrecognized navigation direction bytes."""
    __slots__ = ("value",)
    def __init__(self, value: int):
        self.value = value
    @property
    def name(self) -> str:
        return f"UNKNOWN_{self.value}"
    def __repr__(self) -> str:
        return f"NavigationDirection.UNKNOWN_{self.value}"
    def __int__(self) -> int:
        return self.value
```

Then update the navigation direction parser (around line 188):
```python
    if tag == 0x65 and len(data) >= 2:
        try:
            direction = NavigationDirection(data[1])
        except ValueError:
            direction = _UnknownDirection(data[1])
        return ("navigation_direction", direction)
```

**Step 4: Run tests**

Run: `pytest tests/test_protocol.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add prodilink/protocol.py tests/test_protocol.py
git commit -m "fix: NavigationDirection fallback wraps unknown values with .name property"
```

---

### Task 5: Fix status.py Bugs

Fix `_g()` boolean check, None defaults for unqueried properties, add scroll_direction.

**Files:**
- Modify: `prodilink/status.py:29-30` (_g fix), `prodilink/status.py:88-100` (None defaults), add scroll_direction
- Test: `tests/test_status.py`

**Step 1: Write failing tests**

Add to `tests/test_status.py`:

```python
class TestStatusNoneDefaults:
    def test_hand_none_before_update(self):
        status = FirmwareStatus()
        assert status.hand is None

    def test_mapper_mode_none_before_update(self):
        status = FirmwareStatus()
        assert status.mapper_mode is None

    def test_band_mode_none_before_update(self):
        status = FirmwareStatus()
        assert status.band_mode is None

class TestStatusBooleanRobustness:
    def test_g_treats_nonzero_as_enabled(self):
        """Non-1 nonzero values should still be truthy."""
        data = [0] * 26
        data[0] = 0x01
        data[13] = 2  # gesture = 2 (not 1)
        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.is_gesture_enabled is True

class TestScrollDirection:
    def test_scroll_direction_property(self):
        data = [0] * 18
        data[0] = 0x02
        data[16] = 1
        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.scroll_direction == 1

    def test_scroll_direction_in_dict(self):
        status = FirmwareStatus()
        d = status.to_dict()
        assert "scroll_direction" in d
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_status.py::TestStatusNoneDefaults tests/test_status.py::TestStatusBooleanRobustness tests/test_status.py::TestScrollDirection -v`
Expected: FAIL

**Step 3: Apply fixes**

In `prodilink/status.py`:

Fix `_g()` (line 30):
```python
    def _g(self, idx: int) -> bool:
        return bool(self._general and len(self._general) > idx and self._general[idx] != 0)
```

Fix `mapper_mode`, `hand`, `band_mode` to return None when unqueried:
```python
    @property
    def mapper_mode(self) -> str | None:
        v = self._a(AI.MAPPER_MODE)
        if v is None:
            return None
        return "keyboard" if v == 1 else "mouse"

    @property
    def hand(self) -> str | None:
        v = self._a(AI.HAND)
        if v is None:
            return None
        return "left" if v == 1 else "right"

    @property
    def band_mode(self) -> str | None:
        v = self._a(AI.BAND_MODE)
        if v is None:
            return None
        return "mudra_link" if v == 1 else "mudra_band"
```

Add `scroll_direction` property (after `scroll_speed`):
```python
    @property
    def scroll_direction(self) -> int | None:
        return self._a(AI.SCROLL_DIRECTION)
```

Add `scroll_direction` to `to_dict()` return dict.

**Step 4: Update existing tests for None defaults**

In `tests/test_status.py`:
- `TestAirMouseStatus.test_defaults_before_update`: change `"mouse"` to `None`, `"right"` to `None`, `"mudra_band"` to `None`
- `TestStatusDict.test_empty_status_dict`: change `d["hand"] == "right"` to `d["hand"] is None`

**Step 5: Run all status tests**

Run: `pytest tests/test_status.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add prodilink/status.py tests/test_status.py
git commit -m "fix: status _g() nonzero check, None defaults, add scroll_direction"
```

---

### Task 6: Fix server.py Medium-Severity Bugs

Fix get fallthrough, gesture_config path, update_hid_mapping comment.

**Files:**
- Modify: `prodilink/server.py:232-240` (get fallthrough)
- Modify: `prodilink/commands.py:343-347` (hid mapping comment)

**Step 1: Apply fixes**

In `prodilink/server.py`, the `if cmd == "get":` block (around line 232) needs a return for unknown keys. After the `if key == "hid_mapper":` block, add:
```python
            return {"type": "error", "message": f"Unknown key: {key}"}
```

In `prodilink/commands.py`, update the `update_hid_mapping` docstring:
```python
    @staticmethod
    def update_hid_mapping(data: bytes) -> bytes:
        """Write HID mapping data to the device.

        Template [0x92, 0x03, 0x00]: byte[2] is a placeholder.
        prefix[:2] extracts [0x92, 0x03] (command + sub-command),
        caller's data is appended as the payload.
        """
        prefix = _cmd(FirmwareCommand.UPDATE_HID_MAPPING)
        return bytes(prefix[:2]) + data
```

**Step 2: Run tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 3: Commit**

```bash
git add prodilink/server.py prodilink/commands.py
git commit -m "fix: server get fallthrough, document HID mapping prefix behavior"
```

---

### Task 7: Add Missing MudraLink Methods and Handle Known Notifications

Add scroll speed/direction methods, wire into server, handle known notification types.

**Files:**
- Modify: `prodilink/device.py` (add methods, notification handling)
- Modify: `prodilink/server.py:40-45` (SET_MAP additions)

**Step 1: Add methods and notification handling**

In `prodilink/device.py`, add after `set_hid_frequency` method:
```python
    async def set_scroll_speed(self, speed: int):
        """Set scroll speed."""
        await self._write_cmd(CommandBuilder.set_scroll_speed(speed))

    async def set_scroll_direction(self, direction: int):
        """Set scroll direction."""
        await self._write_cmd(CommandBuilder.set_scroll_direction(direction))
```

In `_handle_command`, replace the catch-all `case _:` with:
```python
            case "stop_advertising" | "firmware_crash" | "sample_type_changed" | "band_connected" | "fuel_gauge_reset":
                logger.debug("System event: %s", event_type)
            case _:
                logger.warning("Unknown notification: %s", data[:8].hex())
```

In `prodilink/server.py`, update `SET_MAP`:
```python
    SET_MAP = {
        "hand": "set_hand",
        "band_mode": "set_band_mode",
        "mapper_mode": "set_mapper_mode",
        "hid_frequency": "set_hid_frequency",
        "scroll_speed": "set_scroll_speed",
        "scroll_direction": "set_scroll_direction",
    }
```

**Step 2: Run all tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 3: Commit**

```bash
git add prodilink/device.py prodilink/server.py
git commit -m "feat: add scroll speed/direction methods, handle known notification types"
```

---

### Task 8: Document TAP Double-Fire Behavior

**Files:**
- Modify: `prodilink/device.py:429-430` (TAP comment)

**Step 1: Add comment**

In `prodilink/device.py`, add comment above TAP button synthesis:
```python
                # TAP gesture also fires on_button("press") for convenience.
                # Users registering both on_gesture and on_button will see TAP twice.
                if isinstance(gesture, GestureType) and gesture == GestureType.TAP:
                    self._fire_callback(self._on_button, "press")
```

**Step 2: Run tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 3: Commit**

```bash
git add prodilink/device.py
git commit -m "docs: document TAP double-fire behavior in device.py"
```

---

### Task 9: Fix CLI Issues

Fix sys.argv mutation, improve --address fallback for bonded devices.

**Files:**
- Modify: `prodilink/cli.py:126-130` (address fallback), `prodilink/cli.py:305-310` (sys.argv)
- Modify: `tools/gesture_mapper.py:116-123` (accept config_path param)

**Step 1: Fix _get_device with discovery fallback**

In `prodilink/cli.py`, replace `_get_device`:
```python
async def _get_device(address=None):
    from .device import MudraLink
    from .ble import BleConnection
    if address:
        # Try bonded/scanned devices first for proper D-Bus details
        found = await BleConnection.discover(timeout=5.0)
        match = next((d for d in found if d.address == address), None)
        if match:
            return MudraLink(match)
        return MudraLink.from_address(address)
    return await MudraLink.discover()
```

**Step 2: Fix _cmd_mapper sys.argv mutation**

In `tools/gesture_mapper.py`, change `main()` signature to accept optional config_path:
```python
async def main(config_path: str | None = None):
    # Handle args only if called standalone (no explicit config_path)
    if config_path is None and len(sys.argv) > 1:
        if sys.argv[1] == "--generate-config":
            print(json.dumps(DEFAULT_CONFIG, indent=2))
            return
        config_path = sys.argv[1]
    ...
```

In `prodilink/cli.py`, replace the sys.argv block in `_cmd_mapper`:
```python
    sys.path.insert(0, str(tools_dir))
    from gesture_mapper import main as mapper_main
    await mapper_main(config_path=args.config)
```

**Step 3: Run tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 4: Commit**

```bash
git add prodilink/cli.py tools/gesture_mapper.py
git commit -m "fix: CLI address fallback for bonded devices, remove sys.argv mutation"
```

---

### Task 10: Create BindingConfig (prodilink/bindings.py)

New module for unified gesture binding configuration.

**Files:**
- Create: `prodilink/bindings.py`
- Create: `tests/test_bindings.py`

**Step 1: Write failing tests**

Create `tests/test_bindings.py`:

```python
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
```

**Step 2: Run tests to see them fail**

Run: `pytest tests/test_bindings.py -v`
Expected: FAIL (module doesn't exist)

**Step 3: Implement prodilink/bindings.py**

```python
"""Unified gesture binding configuration for Prodilink.

Bindings map GestureType names to actions (keystrokes, HID keys, commands).
Replaces the ad-hoc gesture_config dict in server.py.
"""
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
        return {
            "bindings": {
                name: asdict(binding)
                for name, binding in self.bindings.items()
            }
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BindingConfig":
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
        if not path.exists():
            return cls(bindings={})
        data = json.loads(path.read_text())
        return cls.from_dict(data)

    def save(self, path: Path):
        path.write_text(json.dumps(self.to_dict(), indent=2))
```

**Step 4: Run tests**

Run: `pytest tests/test_bindings.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add prodilink/bindings.py tests/test_bindings.py
git commit -m "feat: add BindingConfig model for unified gesture bindings"
```

---

### Task 11: Create BindingExecutor (prodilink/executor.py)

New module for runtime gesture binding execution.

**Files:**
- Create: `prodilink/executor.py`
- Create: `tests/test_executor.py`

**Step 1: Write failing tests**

Create `tests/test_executor.py`:

```python
"""Tests for prodilink.executor - gesture binding runtime execution."""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from prodilink.bindings import GestureBinding, BindingConfig
from prodilink.executor import BindingExecutor
from prodilink.protocol import GestureType


class TestBindingExecutor:
    def _make_executor(self, bindings_dict, device=None):
        bindings = {
            name: GestureBinding(gesture=name, action_type=b["action_type"], value=b["value"])
            for name, b in bindings_dict.items()
        }
        config = BindingConfig(bindings=bindings)
        return BindingExecutor(config, device=device)

    @pytest.mark.asyncio
    async def test_no_binding_does_nothing(self):
        executor = self._make_executor({})
        await executor.execute(GestureType.TAP)

    @pytest.mark.asyncio
    async def test_none_action_does_nothing(self):
        executor = self._make_executor({
            "TAP": {"action_type": "none", "value": ""},
        })
        await executor.execute(GestureType.TAP)

    @pytest.mark.asyncio
    @patch("prodilink.executor.asyncio.create_subprocess_exec")
    async def test_keystroke_calls_ydotool(self, mock_subprocess):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b""))
        mock_proc.returncode = 0
        mock_subprocess.return_value = mock_proc

        executor = self._make_executor({
            "TAP": {"action_type": "keystroke", "value": "space"},
        })
        await executor.execute(GestureType.TAP)
        mock_subprocess.assert_called_once()
        args = mock_subprocess.call_args[0]
        assert args[0] == "ydotool"

    @pytest.mark.asyncio
    async def test_hid_key_calls_device(self):
        mock_device = AsyncMock()
        executor = self._make_executor(
            {"TAP": {"action_type": "hid_key", "value": "0x04"}},
            device=mock_device,
        )
        await executor.execute(GestureType.TAP)
        mock_device.set_hid_mapping.assert_called_once()

    @pytest.mark.asyncio
    async def test_hid_key_no_device_does_not_raise(self):
        executor = self._make_executor({
            "TAP": {"action_type": "hid_key", "value": "0x04"},
        })
        await executor.execute(GestureType.TAP)  # Should not raise

    def test_update_config(self):
        executor = self._make_executor({})
        new_config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "keystroke", "enter"),
        })
        executor.update_config(new_config)
        assert "TAP" in executor._config.bindings
```

**Step 2: Run tests to see them fail**

Run: `pytest tests/test_executor.py -v`
Expected: FAIL (module doesn't exist)

**Step 3: Implement prodilink/executor.py**

```python
"""Gesture binding executor for Prodilink.

Executes gesture bindings at runtime: keystrokes via ydotool,
HID keys via device firmware, or shell commands.
"""
import asyncio
import logging
from typing import TYPE_CHECKING

from .bindings import BindingConfig
from .protocol import GestureType

if TYPE_CHECKING:
    from .device import MudraLink

logger = logging.getLogger("prodilink.executor")

KEY_CODES = {
    "enter": "28", "space": "57", "backspace": "14", "tab": "15",
    "escape": "1", "up": "103", "down": "108", "left": "105", "right": "106",
    "volumeup": "115", "volumedown": "114", "mute": "113",
    "playpause": "164", "nextsong": "163", "previoussong": "165",
    "a": "30", "b": "48", "c": "46", "d": "32", "e": "18", "f": "33",
    "g": "34", "h": "35", "i": "23", "j": "36", "k": "37", "l": "38",
    "m": "50", "n": "49", "o": "24", "p": "25", "q": "16", "r": "19",
    "s": "31", "t": "20", "u": "22", "v": "47", "w": "17", "x": "45",
    "y": "21", "z": "44",
    "1": "2", "2": "3", "3": "4", "4": "5", "5": "6",
    "6": "7", "7": "8", "8": "9", "9": "10", "0": "11",
    "f1": "59", "f2": "60", "f3": "61", "f4": "62", "f5": "63",
    "f6": "64", "f7": "65", "f8": "66", "f9": "67", "f10": "68",
    "f11": "87", "f12": "88",
    "leftctrl": "29", "leftshift": "42", "leftalt": "56", "leftmeta": "125",
    "rightctrl": "97", "rightshift": "54", "rightalt": "100",
}


class BindingExecutor:
    """Executes gesture bindings during a live session."""

    def __init__(self, config: BindingConfig, device: "MudraLink | None" = None):
        self._config = config
        self._device = device

    def update_config(self, config: BindingConfig):
        self._config = config

    def set_device(self, device: "MudraLink | None"):
        self._device = device

    async def execute(self, gesture: GestureType):
        name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
        binding = self._config.bindings.get(name)
        if not binding or binding.action_type == "none":
            return
        try:
            match binding.action_type:
                case "keystroke":
                    await self._simulate_key(binding.value)
                case "hid_key":
                    await self._write_hid(binding.value)
                case "command":
                    await self._run_command(binding.value)
        except Exception:
            logger.exception("Error executing binding for %s", name)

    async def _simulate_key(self, keys_str: str):
        keys = keys_str.split()
        codes = []
        for k in keys:
            code = KEY_CODES.get(k.lower())
            if code:
                codes.append(f"{code}:1")
        for k in reversed(keys):
            code = KEY_CODES.get(k.lower())
            if code:
                codes.append(f"{code}:0")
        if not codes:
            logger.warning("No valid key codes for: %s", keys_str)
            return
        proc = await asyncio.create_subprocess_exec(
            "ydotool", "key", *codes,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode:
            logger.warning("ydotool error: %s", stderr.decode(errors="ignore"))

    async def _write_hid(self, value: str):
        if not self._device:
            logger.warning("No device connected, cannot write HID key: %s", value)
            return
        try:
            hid_byte = int(value, 16) if value.startswith("0x") else int(value)
            await self._device.set_hid_mapping(bytes([hid_byte]))
        except (ValueError, TypeError) as e:
            logger.warning("Invalid HID key value %s: %s", value, e)

    async def _run_command(self, command: str):
        proc = await asyncio.create_subprocess_exec(
            "sh", "-c", command,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode:
            logger.warning("Command failed (%s): %s", command, stderr.decode(errors="ignore"))
```

**Step 4: Run tests**

Run: `pytest tests/test_executor.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add prodilink/executor.py tests/test_executor.py
git commit -m "feat: add BindingExecutor for runtime gesture binding execution"
```

---

### Task 12: Integrate Bindings into Server

Replace ad-hoc gesture_config with BindingConfig + BindingExecutor.

**Files:**
- Modify: `prodilink/server.py` (imports, init, callbacks, command handlers)

**Step 1: Update server.py**

Add imports at top:
```python
from .bindings import GestureBinding, BindingConfig
from .executor import BindingExecutor
```

In `__init__`, replace `self.gesture_config: dict = {}` with:
```python
        self._config_path = Path(__file__).parent / "gesture_config.json"
        self.binding_config = BindingConfig.load(self._config_path)
        self.executor = BindingExecutor(self.binding_config)
```

In `_register_device_callbacks`, update `on_gesture`:
```python
        @d.on_gesture
        def on_gesture(gesture):
            name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
            asyncio.create_task(self.broadcast({"type": "gesture", "value": name}))
            asyncio.create_task(self.executor.execute(gesture))
```

After `_register_device_callbacks` is called (after line 182 in connect), add:
```python
                self.executor.set_device(self.device)
```

Replace gesture config command handlers with:
```python
        if cmd == "set_gesture_binding":
            gesture = msg.get("gesture", "")
            action = msg.get("action", {})
            binding = GestureBinding(
                gesture=gesture,
                action_type=action.get("action_type", "keystroke"),
                value=action.get("value", ""),
            )
            self.binding_config.bindings[gesture] = binding
            errors = self.binding_config.validate()
            if errors:
                return {"type": "warning", "message": "; ".join(errors),
                        "action": f"set binding for {gesture}"}
            self.executor.update_config(self.binding_config)
            return {"type": "ok", "action": f"set binding for {gesture}"}

        if cmd == "get_gesture_config":
            return {"type": "gesture_config", "config": self.binding_config.to_dict()}

        if cmd == "save_gesture_config":
            self.binding_config.save(self._config_path)
            return {"type": "ok", "action": "saved gesture config"}

        if cmd == "load_gesture_config":
            self.binding_config = BindingConfig.load(self._config_path)
            self.executor.update_config(self.binding_config)
            return {"type": "gesture_config", "config": self.binding_config.to_dict()}

        if cmd == "sync_to_device":
            if not self.device or not self.device.is_connected:
                return {"type": "error", "message": "Not connected"}
            hid_bindings = {
                name: b for name, b in self.binding_config.bindings.items()
                if b.action_type == "hid_key"
            }
            if not hid_bindings:
                return {"type": "error", "message": "No HID bindings to sync"}
            for name, binding in hid_bindings.items():
                try:
                    hid_byte = int(binding.value, 16) if binding.value.startswith("0x") else int(binding.value)
                    await self.device.set_hid_mapping(bytes([hid_byte]))
                except Exception as e:
                    return {"type": "error", "message": f"Failed to sync {name}: {e}"}
            return {"type": "ok", "action": f"synced {len(hid_bindings)} HID binding(s) to device"}
```

Update on_disconnect callback:
```python
        @d.on_disconnect
        def on_disconnect():
            self.device = None
            self.executor.set_device(None)
            asyncio.create_task(self.broadcast({"type": "disconnected"}))
```

**Step 2: Run all tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 3: Commit**

```bash
git add prodilink/server.py
git commit -m "feat: integrate BindingConfig and BindingExecutor into WebSocket server"
```

---

### Task 13: Deprecate gesture_mapper.py

**Files:**
- Modify: `tools/gesture_mapper.py`

**Step 1: Add deprecation warning**

At the top of `main()` in `tools/gesture_mapper.py`, add:
```python
    import warnings
    warnings.warn(
        "gesture_mapper.py is deprecated. Use 'prodilink serve' for the web UI "
        "with integrated gesture binding execution.",
        DeprecationWarning,
        stacklevel=2,
    )
```

**Step 2: Run tests**

Run: `pytest tests/ -v`
Expected: PASS

**Step 3: Commit**

```bash
git add tools/gesture_mapper.py
git commit -m "deprecate: gesture_mapper.py in favor of prodilink serve"
```

---

### Task 14: Run Full Test Suite and Final Verification

**Step 1: Run all tests**

Run: `pytest tests/ -v`
Expected: ALL PASS

**Step 2: Run import check**

Run: `python -c "from prodilink import MudraLink; from prodilink.bindings import BindingConfig; from prodilink.executor import BindingExecutor; print('All imports OK')"`
Expected: "All imports OK"

**Step 3: Verify no regressions**

Run: `pytest tests/ -v --tb=short`
Expected: ALL PASS

**Step 4: Commit any remaining fixes**

If any tests fail, fix and commit with descriptive message.

---

### Task 15: Final Review

**Step 1: Review all changes**

Run: `git log --oneline main..HEAD`
Review the full changeset.

**Step 2: Ensure clean working tree**

Run: `git status`
No untracked files that should be committed.
