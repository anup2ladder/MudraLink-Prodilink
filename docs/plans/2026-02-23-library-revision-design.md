# Prodilink Library Revision Design

**Date:** 2026-02-23
**Scope:** Full audit + refactor + unified gesture binding system

## Summary

Comprehensive revision of the Prodilink library addressing 2 critical bugs, 4 high-severity issues, ~10 medium/low issues, and replacing the three disconnected gesture binding systems with a unified model.

---

## Section 1: Critical Bug Fixes

### 1a. Remove RESET_MAPPER_MODE (RE error)

`RESET_MAPPER_MODE` produces `[0x9a, 0x01, 0x00]` — identical to `SET_MAPPER_MODE(mode=1)` (keyboard). The RE almost certainly misidentified "set keyboard mode" as "reset mapper." Mapper modes are 0-indexed: mouse=0, keyboard=1.

**Fix:**
- Remove `FirmwareCommand.RESET_MAPPER_MODE` from enum
- Remove from `COMMAND_BYTES`
- Remove `CommandBuilder.reset_mapper_mode()`
- Remove the test
- Add comment noting the RE ambiguity

### 1b. Fix ENTER_TO_DFU_MODE byte collision

Both `GET_FIRMWARE_VERSION` and `ENTER_TO_DFU_MODE` map to `[0x01]`. Cannot verify correct DFU byte without device testing.

**Fix:**
- Add `# TODO: verify — collides with GET_FIRMWARE_VERSION` comment
- Add safety warning log in `CommandBuilder.enter_dfu()`
- Do NOT remove — make collision visible and safe

### 1c. Fix asyncio.get_event_loop() deprecation

In `device.py` `get_hid_mapper()`: replace `asyncio.get_event_loop()` with `asyncio.get_running_loop()`.

### 1d. Add concurrency guard to _mapper_data_future

Add `self._mapper_lock = asyncio.Lock()` to `MudraLink.__init__()`. Wrap the create-future/await/cleanup in `get_hid_mapper()` with `async with self._mapper_lock`.

### 1e. Fix _handle_disconnect thread safety

Capture event loop reference in `connect()`: `self._loop = asyncio.get_running_loop()`. Use `self._loop.call_soon_threadsafe(asyncio.ensure_future, self._attempt_reconnect())` in `_handle_disconnect`.

### 1f. Fix NavigationDirection fallback

Wrap raw int from failed `NavigationDirection()` lookup in a simple object with `.name` property returning `f"UNKNOWN_{value}"`, preventing `AttributeError` crashes in downstream code.

---

## Section 2: Medium-Severity Fixes

### 2a. Document update_hid_mapping prefix behavior

`prefix[:2]` drops byte[2] (placeholder) from `[0x92, 0x03, 0x00]`. This is correct — `92 03` is the command prefix, data follows. Add clarifying comment, no code change.

### 2b. Fix gesture_config.json path

Replace `Path("gesture_config.json")` (CWD-dependent) with `Path(__file__).parent / "gesture_config.json"` or configurable path.

### 2c. Fix server.py cmd=="get" fallthrough

Add `else: return {"type": "error", "message": f"Unknown key: {key}"}` after the `hid_mapper` check.

### 2d. Fix status.py _g() boolean check

Change `self._general[idx] == 1` to `self._general[idx] != 0` for robustness with non-binary firmware flags.

### 2e. Fix status defaults for unqueried properties

`hand`, `mapper_mode`, `band_mode` return `None` when status hasn't been fetched, instead of silently defaulting.

### 2f. Add scroll_direction property to FirmwareStatus

Read from `AirMouseStatusIndex.SCROLL_DIRECTION` (index 16). Expose as property and include in `to_dict()`.

### 2g. Add missing MudraLink methods

- `set_scroll_speed(speed: int)` wrapping `CommandBuilder.set_scroll_speed()`
- `set_scroll_direction(direction: int)` wrapping `CommandBuilder.set_scroll_direction()`
- Wire both into `server.py` `SET_MAP`

### 2h. Handle known notification types

Add `_handle_command` cases for `"stop_advertising"`, `"firmware_crash"`, `"band_connected"`, `"fuel_gauge_reset"` at `DEBUG` level instead of catch-all `WARNING`.

---

## Section 3: Unified Gesture Binding System

### Problem

Three disconnected binding systems:
1. `tools/gesture_mapper.py` — reads `gesture_config.json`, simulates keystrokes via ydotool
2. `prodilink/server.py` — stores bindings in memory, saves JSON, never executes
3. HID mapper — writes binary blobs to device firmware

### Solution: Unified Binding Model

A binding maps a `GestureType` to an `Action`. Actions can be software-side (keystroke simulation) or device-side (HID keycode).

### New file: prodilink/bindings.py

```python
@dataclass
class GestureBinding:
    gesture: str          # GestureType name, e.g. "TAP", "LEFT_PINCH"
    action_type: str      # "keystroke", "hid_key", "command", "none"
    value: str            # e.g. "ctrl+c", "0x04" (HID keycode), "notify-send hello"

@dataclass
class BindingConfig:
    bindings: dict[str, GestureBinding]

    def validate(self) -> list[str]:
        """Validate gesture names against GestureType enum."""

    def to_dict(self) -> dict

    @classmethod
    def from_dict(cls, data: dict) -> "BindingConfig"

    @classmethod
    def load(cls, path: Path) -> "BindingConfig"

    def save(self, path: Path)
```

### New file: prodilink/executor.py

```python
class BindingExecutor:
    """Executes gesture bindings during a live session."""

    def __init__(self, config: BindingConfig, device: MudraLink | None = None):
        self._config = config
        self._device = device

    async def execute(self, gesture: GestureType):
        """Look up binding and execute."""
        match binding.action_type:
            case "keystroke": await self._simulate_key(binding.value)
            case "hid_key":   await self._write_hid(binding.value)
            case "command":   await self._run_command(binding.value)

    async def sync_to_device(self):
        """Write all HID-type bindings to device firmware."""
```

### Changes to server.py

- Replace ad-hoc `gesture_config` dict with `BindingConfig`
- Create `BindingExecutor` on connect
- Hook `BindingExecutor.execute()` into gesture callback
- `set_gesture_binding` validates gesture names against `GestureType`
- Add `sync_to_device` command for writing HID bindings to device

### Changes to device.py

- Add integration point for executor in gesture callback
- No structural changes — executor is composed, not inherited

### gesture_mapper.py deprecation

- Keep working with deprecation notice pointing to `prodilink serve`
- Becomes thin wrapper around `BindingConfig.load()` + `BindingExecutor`

### Data flow

```
Web UI → set_gesture_binding → BindingConfig (validated) → save to JSON
                                                         → BindingExecutor.execute() (software bindings)
                                                         → sync_to_device() (HID to device firmware)
```

---

## Section 4: Low-Severity Fixes & Cleanup

### 4a. Fix sys.argv mutation in CLI

Replace `sys.argv` modification in `_cmd_mapper` with explicit argument passing to `mapper_main()`.

### 4b. Document TAP double-fire behavior

TAP fires both `on_button("press")` and `on_gesture(TAP)`. Document this as intentional behavior or make configurable.

### 4c. Fix navigation_delta callback pattern

Replace inlined try/except with `self._fire_callback(self._on_nav_delta, *payload)`.

### 4d. Replace deprecated asyncio.ensure_future

In `server.py`: replace all `asyncio.ensure_future(self.broadcast(...))` with `asyncio.create_task(...)`. Same in `ble.py`.

### 4e. Fix from_address for bonded devices

Add fallback scan in `from_address` if direct connection fails, matching server's connect logic.

### 4f. CLI --address bonded device workaround

Use the same fallback from 4e in `_get_device`.

### 4g. Validate gesture config names

`BindingConfig.validate()` checks all gesture names against `GestureType.__members__`.

---

## Section 5: Testing

- Update `tests/test_commands.py` for removed `RESET_MAPPER_MODE`
- Test `BindingConfig` validation (valid/invalid gesture names, round-trip serialization)
- Test `BindingExecutor` (mock device, mock subprocess)
- Test `_mapper_data_future` concurrency guard
- Test status property `None` defaults
- Test `NavigationDirection` unknown value handling

---

## Files Modified

| File | Changes |
|---|---|
| `prodilink/protocol.py` | NavigationDirection fallback |
| `prodilink/commands.py` | Remove RESET_MAPPER_MODE, DFU warning, document HID prefix |
| `prodilink/status.py` | Fix _g(), None defaults, add scroll_direction |
| `prodilink/ble.py` | Thread-safe disconnect, replace ensure_future |
| `prodilink/device.py` | get_running_loop, mapper lock, add scroll methods, known notifications |
| `prodilink/server.py` | BindingConfig integration, fix get fallthrough, fix path, SET_MAP additions |
| `prodilink/cli.py` | Fix sys.argv, fix --address, update gesture_mapper call |
| `prodilink/bindings.py` | **NEW** — BindingConfig dataclass |
| `prodilink/executor.py` | **NEW** — BindingExecutor |
| `tools/gesture_mapper.py` | Deprecation notice, thin wrapper |
| `tests/test_commands.py` | Update for removed RESET_MAPPER_MODE |
| `tests/test_bindings.py` | **NEW** — binding validation tests |
| `tests/test_executor.py` | **NEW** — executor tests |
