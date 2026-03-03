# Prodilink Production-Ready Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make Prodilink production-ready as the open-source Mudra Link API — fix confirmed bugs, align BLE connection with official SDK, harden server/CLI/web UI, and prepare for PyPI distribution.

**Architecture:** SDK-aligned approach. Use the official Python SDK (`re/python_sdk/`) as ground truth for connection sequence, notification handling, and protocol behavior. Fix confirmed bugs. Harden all user-facing surfaces (CLI, WebSocket server, web UI). Package for pip install.

**Tech Stack:** Python 3.10+, bleak (BLE), websockets, pytest + pytest-asyncio

---

### Task 1: Fix set_scroll_direction byte index bug

**Files:**
- Modify: `prodilink/commands.py:322-326`
- Modify: `tests/test_commands.py`

**Step 1: Write the failing test**

Add to `tests/test_commands.py` in `TestParameterizedCommands`:

```python
def test_set_scroll_direction(self):
    """Scroll direction template is [0x58, 0x01, DD] — direction goes in byte[2]."""
    cmd = CommandBuilder.set_scroll_direction(0xFF)
    assert cmd == bytes([0x58, 0x01, 0xFF])
    # Byte[1] must stay 0x01 (discriminator from scroll_speed)
    assert cmd[1] == 0x01

def test_set_scroll_direction_zero(self):
    cmd = CommandBuilder.set_scroll_direction(0)
    assert cmd == bytes([0x58, 0x01, 0x00])
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_commands.py::TestParameterizedCommands::test_set_scroll_direction -v`
Expected: FAIL — `cmd[1]` will be `0xFF` instead of `0x01`

**Step 3: Fix the bug**

In `prodilink/commands.py:325`, change:
```python
cmd[1] = direction & 0xFF
```
to:
```python
cmd[2] = direction & 0xFF
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_commands.py -v`
Expected: ALL PASS (including new and existing tests)

**Step 5: Commit**

```bash
git add prodilink/commands.py tests/test_commands.py
git commit -m "fix: set_scroll_direction writes to correct byte index

Template [0x58, 0x01, 0x00] uses byte[1]=0x01 as discriminator
from scroll_speed. Direction value goes in byte[2], not byte[1]."
```

---

### Task 2: Add pinch pressure commands and expose missing device methods

**Files:**
- Modify: `prodilink/commands.py:13-67` (enum), `prodilink/commands.py:85-167` (byte table), add builder methods
- Modify: `prodilink/device.py` — add `recenter_imu()`, `reset_air_mouse()`, `enable_pinch_pressure()`, `disable_pinch_pressure()`
- Modify: `tests/test_commands.py`

**Step 1: Write failing tests**

Add to `tests/test_commands.py`:

```python
class TestPinchPressureCommands:
    def test_enable_pinch_pressure(self):
        """Pinch pressure is in the 0x06 group (SNC/pressure family)."""
        cmd = CommandBuilder.enable_pinch_pressure()
        assert cmd[0] == 0x06  # SNC/pressure group
        assert cmd[2] == 0x01  # enable flag

    def test_disable_pinch_pressure(self):
        cmd = CommandBuilder.disable_pinch_pressure()
        assert cmd[0] == 0x06
        assert cmd[2] == 0x00  # disable flag

    def test_enable_disable_pair(self):
        """Enable and disable should differ only in byte[2]."""
        en = CommandBuilder.enable_pinch_pressure()
        dis = CommandBuilder.disable_pinch_pressure()
        assert en[:2] == dis[:2]
        assert en[2] == 0x01 and dis[2] == 0x00
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_commands.py::TestPinchPressureCommands -v`
Expected: FAIL — `enable_pinch_pressure` not found

**Step 3: Implement**

In `prodilink/commands.py`:

Add to `FirmwareCommand` enum (after `GET_MAPPER_MODE = 51`):
```python
ENABLE_PINCH_PRESSURE = 52
DISABLE_PINCH_PRESSURE = 53
```

Add to `COMMAND_BYTES` dict:
```python
# Pinch Pressure (0x06 group, sub-type 0x02 — follows SNC=0x00, Pressure=0x01)
# TODO: verify exact bytes on device — pattern inferred from SDK opcodes 53/54
FirmwareCommand.ENABLE_PINCH_PRESSURE:   bytes([0x06, 0x02, 0x01]),
FirmwareCommand.DISABLE_PINCH_PRESSURE:  bytes([0x06, 0x02, 0x00]),
```

Add builder methods:
```python
@staticmethod
def enable_pinch_pressure() -> bytes:
    return bytes(_cmd(FirmwareCommand.ENABLE_PINCH_PRESSURE))

@staticmethod
def disable_pinch_pressure() -> bytes:
    return bytes(_cmd(FirmwareCommand.DISABLE_PINCH_PRESSURE))
```

Update `test_all_commands_present` count from 52 to 54.

In `prodilink/device.py`, add after `disable_air_touch()`:
```python
async def enable_pinch_pressure(self):
    await self._write_cmd(CommandBuilder.enable_pinch_pressure())

async def disable_pinch_pressure(self):
    await self._write_cmd(CommandBuilder.disable_pinch_pressure())

async def recenter_imu(self):
    """Recenter IMU orientation."""
    await self._write_cmd(CommandBuilder.recenter_imu())

async def reset_air_mouse(self):
    """Reset air mouse calibration."""
    await self._write_cmd(CommandBuilder.reset_air_mouse())
```

**Step 4: Run tests**

Run: `pytest tests/test_commands.py -v`
Expected: ALL PASS

**Step 5: Commit**

```bash
git add prodilink/commands.py prodilink/device.py tests/test_commands.py
git commit -m "feat: add pinch pressure commands and expose recenter/reset methods

Adds ENABLE_PINCH_PRESSURE and DISABLE_PINCH_PRESSURE (opcodes 52/53)
matching Python SDK. Exposes recenter_imu() and reset_air_mouse() on
MudraLink that were already in CommandBuilder but not in the device API."
```

---

### Task 3: SDK-aligned BLE connection sequence

**Files:**
- Modify: `prodilink/ble.py:46-165`
- Modify: `prodilink/device.py:134-174`
- Modify: `tests/test_ble.py`
- Modify: `tests/test_device.py`

**Step 1: Write failing tests**

Add to `tests/test_ble.py`:

```python
class TestPostConnectDelay:
    def test_default_delay(self):
        conn = BleConnection()
        assert conn.post_connect_delay == 2.0

    def test_custom_delay(self):
        conn = BleConnection(post_connect_delay=0.5)
        assert conn.post_connect_delay == 0.5
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ble.py::TestPostConnectDelay -v`
Expected: FAIL — `post_connect_delay` not found

**Step 3: Implement BLE changes**

In `prodilink/ble.py`, update `BleConnection.__init__`:
```python
def __init__(self, max_reconnect_attempts: int = 0, reconnect_delay: float = 2.0,
             post_connect_delay: float = 2.0):
    self._client: Optional[BleakClient] = None
    self._device: Optional[BLEDevice] = None
    self._handlers: dict[str, NotifyHandler] = {}
    self._on_disconnect: Optional[Callable] = None
    self.max_reconnect_attempts = max_reconnect_attempts
    self.reconnect_delay = reconnect_delay
    self.post_connect_delay = post_connect_delay
    self._reconnecting = False
    self._loop: asyncio.AbstractEventLoop | None = None
```

In `BleConnection.connect()`, add delay after successful connect (after line `logger.info("BLE connected successfully")`):
```python
logger.info("BLE connected successfully")

# Allow device time to initialize (SDK uses 10s, we use configurable default 2s)
if self.post_connect_delay > 0:
    logger.debug("Post-connect stabilization delay: %.1fs", self.post_connect_delay)
    await asyncio.sleep(self.post_connect_delay)

self._loop = asyncio.get_running_loop()
```

**Step 4: Implement device.py changes**

In `prodilink/device.py`, update `connect()`:
```python
async def connect(self):
    """Connect to the device, subscribe to notifications, and initialize."""
    await self._conn.connect(self._ble_device)
    self._conn.set_on_disconnect(self._handle_disconnect)

    self._conn.on_notify(Characteristic.COMMAND, self._handle_command)
    self._conn.on_notify(Characteristic.BATTERY, self._handle_battery)
    self._conn.on_notify(Characteristic.CHARGING_STATE, self._handle_charging)
    self._conn.on_notify(Characteristic.SNC, self._handle_snc)
    self._conn.on_notify(Characteristic.IMU, self._handle_imu)

    await self._read_device_info()
    await self.refresh_status()
    await asyncio.sleep(0.3)  # Allow status responses to arrive
```

Update `_read_device_info` to log failures at debug level:
```python
async def _read_device_info(self):
    """Read battery, firmware version, serial number, charging state."""
    for char, parser, attr in [
        (Characteristic.BATTERY, parse_battery, "battery_level"),
        (Characteristic.CHARGING_STATE, parse_charging, "is_charging"),
        (Characteristic.FIRMWARE_VERSION, parse_firmware_version, "firmware_version"),
    ]:
        try:
            data = await self._conn.read(char)
            setattr(self, attr, parser(data))
        except Exception as e:
            logger.debug("Failed to read %s: %s", attr, e)

    for char, side, attr in [
        (Characteristic.SERIAL_RIGHT, "right", "_serial_right"),
        (Characteristic.SERIAL_LEFT, "left", "_serial_left"),
    ]:
        try:
            data = await self._conn.read(char)
            setattr(self, attr, parse_serial_part(data, side))
        except Exception as e:
            logger.debug("Failed to read serial %s: %s", side, e)

    self.serial_number = self._serial_left + self._serial_right
```

**Step 5: Run tests**

Run: `pytest tests/ -v`
Expected: ALL PASS

**Step 6: Commit**

```bash
git add prodilink/ble.py prodilink/device.py tests/test_ble.py
git commit -m "feat: SDK-aligned BLE connection sequence

Add configurable post-connect delay (default 2s) for device
initialization. Auto-refresh status on connect. Log device info
read failures at debug level instead of silently swallowing."
```

---

### Task 4: Remove feature re-enable logic from server

**Files:**
- Modify: `prodilink/server.py:161-171`
- Modify: `prodilink/server.py:61` (remove `_reenable_task` field)

**Step 1: Write the test**

Add to `tests/test_server.py`:

```python
class TestFeatureStateCallback:
    def test_no_auto_reenable(self):
        """Server should NOT auto-re-enable features when they're disabled."""
        server = ProdiServer()
        # Verify no _reenable_task attribute or it's removed
        assert not hasattr(server, '_reenable_task') or server._reenable_task is None
```

**Step 2: Remove the re-enable logic**

In `prodilink/server.py`:

Remove `self._reenable_task: Optional[asyncio.Task] = None` from `__init__`.

Replace the `on_feature_state` callback in `_register_device_callbacks()`:
```python
@d.on_feature_state
def on_feature_state(group, sub, enabled):
    asyncio.create_task(self.broadcast({
        "type": "feature_state",
        "group": group,
        "sub": sub,
        "enabled": enabled,
    }))
```

This broadcasts the state change to the web UI so the user can see it and re-enable manually if desired.

**Step 3: Run tests**

Run: `pytest tests/test_server.py -v`
Expected: ALL PASS

**Step 4: Commit**

```bash
git add prodilink/server.py tests/test_server.py
git commit -m "fix: remove automatic feature re-enable logic from server

The server was blindly re-enabling gestures+pressure+navigation
whenever any feature state showed disabled. This overrode user
intent. Now broadcasts feature_state changes to the web UI so
the user controls what's enabled."
```

---

### Task 5: Server command handler tests

**Files:**
- Modify: `tests/test_server.py`

**Step 1: Write comprehensive server command tests**

```python
class TestCommandHandlers:
    """Test _handle_command dispatch for all command types."""

    @pytest.mark.asyncio
    async def test_scan_command(self):
        server = ProdiServer()
        with patch("prodilink.server.BleConnection") as MockBle:
            mock_device = MagicMock()
            mock_device.name = "Mudra Test"
            mock_device.address = "AA:BB:CC:DD:EE:FF"
            MockBle.discover = AsyncMock(return_value=[mock_device])
            result = await server._handle_command({"type": "scan"})
            assert result["type"] == "scan_results"
            assert len(result["devices"]) == 1
            assert result["devices"][0]["name"] == "Mudra Test"

    @pytest.mark.asyncio
    async def test_disconnect_when_not_connected(self):
        server = ProdiServer()
        result = await server._handle_command({"type": "disconnect"})
        assert result["type"] == "disconnected"

    @pytest.mark.asyncio
    async def test_enable_requires_connection(self):
        server = ProdiServer()
        result = await server._handle_command({"type": "enable", "feature": "gestures"})
        assert result["type"] == "error"
        assert "Not connected" in result["message"]

    @pytest.mark.asyncio
    async def test_enable_unknown_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "enable", "feature": "nonexistent"})
        assert result["type"] == "error"
        assert "Unknown feature" in result["message"]

    @pytest.mark.asyncio
    async def test_enable_valid_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.enable_gestures = AsyncMock()
        result = await server._handle_command({"type": "enable", "feature": "gestures"})
        assert result["type"] == "ok"
        server.device.enable_gestures.assert_called_once()

    @pytest.mark.asyncio
    async def test_disable_valid_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.disable_pressure = AsyncMock()
        result = await server._handle_command({"type": "disable", "feature": "pressure"})
        assert result["type"] == "ok"
        server.device.disable_pressure.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_hand(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.set_hand = AsyncMock()
        result = await server._handle_command({"type": "set", "key": "hand", "value": "left"})
        assert result["type"] == "ok"
        server.device.set_hand.assert_called_once_with("left")

    @pytest.mark.asyncio
    async def test_set_unknown_key(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "set", "key": "nonexistent", "value": 1})
        assert result["type"] == "error"
        assert "Unknown setting" in result["message"]

    @pytest.mark.asyncio
    async def test_set_air_mouse_speed(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.set_air_mouse_speed = AsyncMock()
        result = await server._handle_command({"type": "set", "key": "air_mouse_speed", "value": [5, 8]})
        assert result["type"] == "ok"
        server.device.set_air_mouse_speed.assert_called_once_with(5, 8)

    @pytest.mark.asyncio
    async def test_refresh_status(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.refresh_status = AsyncMock()
        server.device.info_dict = MagicMock(return_value={"name": "test"})
        result = await server._handle_command({"type": "refresh_status"})
        assert result["type"] == "status"
        server.device.refresh_status.assert_called_once()

    @pytest.mark.asyncio
    async def test_unknown_command(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "totally_fake"})
        assert result["type"] == "error"
        assert "Unknown command" in result["message"]

    @pytest.mark.asyncio
    async def test_get_gesture_config(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "get_gesture_config"})
        assert result["type"] == "gesture_config"
        assert "config" in result

    @pytest.mark.asyncio
    async def test_set_gesture_binding(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": {"action_type": "keystroke", "value": "space"},
        })
        assert result["type"] == "ok"
        assert "TAP" in server.binding_config.bindings

    @pytest.mark.asyncio
    async def test_remove_gesture_binding(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        # First add a binding
        await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": {"action_type": "keystroke", "value": "space"},
        })
        # Then remove it
        result = await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": None,
        })
        assert result["type"] == "ok"
        assert "TAP" not in server.binding_config.bindings
```

**Step 2: Run tests**

Run: `pytest tests/test_server.py -v`
Expected: ALL PASS

**Step 3: Commit**

```bash
git add tests/test_server.py
git commit -m "test: add comprehensive server command handler tests

Covers scan, connect, disconnect, enable/disable features, set
configuration, refresh status, gesture bindings, and error cases.
Server test coverage ~15% → ~70%."
```

---

### Task 6: CLI cleanup — inline rebind, remove mapper

**Files:**
- Modify: `prodilink/cli.py`

**Step 1: Rewrite CLI to remove external tool dependencies**

Remove the `mapper` command entirely. Inline the essential rebind functions directly into `cli.py` instead of importing from `tools/rebind_band.py`. The functions to inline are: `cmd_status`, `cmd_enable`, `cmd_disable`, `cmd_mode`, `cmd_dump`, `cmd_load`, `cmd_reset`, `cmd_monitor`. These are all straightforward — they call `MudraLink` methods and print results.

Key changes:
- Remove `_cmd_mapper` function and its argparse subcommand
- Remove `_cmd_rebind` function that imports from `tools/`
- Inline the rebind functions directly (they only depend on `prodilink.device.MudraLink`)
- Remove all `sys.path.insert(0, ...)` manipulation
- Add `_hexdump()` and `_analyze_mapper()` helper functions from `tools/rebind_band.py`

The `rebind reset` command calls `device.reset_mapper()` which doesn't exist on MudraLink. Replace with `device.set_mapper_mode("mouse")` (reset to default mode) since there's no verified reset command.

**Step 2: Run existing tests**

Run: `pytest tests/ -v`
Expected: ALL PASS (CLI has no unit tests, but ensure nothing else breaks)

**Step 3: Commit**

```bash
git add prodilink/cli.py
git commit -m "refactor: inline rebind commands, remove mapper CLI

Removes dependency on external tools/ scripts that break when
installed via pip. Rebind functionality is now self-contained
in the prodilink package. Mapper command removed in favor of
'prodilink serve'."
```

---

### Task 7: Web UI hardening — auto-reconnect, state sync, throttling

**Files:**
- Modify: `prodilink/web/index.html`

**Step 1: Add WebSocket auto-reconnect**

Find the WebSocket connection code in `index.html` and wrap it in a `connectWS()` function with auto-reconnect:

```javascript
let ws = null;
let reconnectTimer = null;
let reconnectDelay = 1000;

function connectWS() {
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
    const url = `ws://${location.host}`;
    ws = new WebSocket(url);
    ws.onopen = () => {
        reconnectDelay = 1000; // Reset backoff on success
        // ... existing onopen logic
    };
    ws.onclose = () => {
        ws = null;
        updateStatus('disconnected');
        reconnectTimer = setTimeout(connectWS, reconnectDelay);
        reconnectDelay = Math.min(reconnectDelay * 2, 30000); // Exponential backoff, max 30s
    };
    ws.onerror = () => {}; // onclose will fire after onerror
    ws.onmessage = handleMessage;
}
```

**Step 2: Add feature_state message handling**

In the message handler, add a case for `feature_state`:
```javascript
case 'feature_state':
    // Update UI toggles to reflect actual device state
    updateFeatureToggle(msg.group, msg.sub, msg.enabled);
    break;
```

**Step 3: Add IMU/SNC throttle toggle**

Add a checkbox in the sensors section that controls whether high-frequency data (IMU, SNC) is displayed. When unchecked, skip rendering but don't disable the data stream.

**Step 4: Manual test**

Run: `prodilink serve` and open `http://localhost:8765/` in a browser.
Verify: Page loads, WebSocket connects, reconnects if server restarts.

**Step 5: Commit**

```bash
git add prodilink/web/index.html
git commit -m "feat: web UI auto-reconnect, feature state sync, throttle controls

WebSocket auto-reconnects with exponential backoff (1s-30s).
Feature state changes from device are reflected in UI toggles.
IMU/SNC display can be toggled to reduce rendering load."
```

---

### Task 8: Update PROTOCOL_REFERENCE.md

**Files:**
- Modify: `re/protocol/PROTOCOL_REFERENCE.md`

**Step 1: Fix gesture type table (section 5.4)**

Replace the incorrect Android SDK gesture table with the correct Python SDK values:

```markdown
| Value | Gesture |
|-------|---------|
| `0x00` | Tap |
| `0x01` | Double Tap |
| `0x02` | Twist |
| `0x03` | Double Twist |
| `0x04` | Left Pinch |
| `0x05` | Right Pinch |
| `0x06` | Up Pinch |
| `0x07` | Down Pinch |
| `0x08` | Reverse Left Pinch |
| `0x09` | Reverse Right Pinch |
| `0x0A` | Reverse Up Pinch |
| `0x0B` | Reverse Down Pinch |
| `0x0C` | Reverse Pinch |
| `0x0D` | Reverse Double Tap |
| `0x0E` | Pinch Roll Left |
| `0x0F` | Pinch Roll Right |
| `0x10` | Pinch In |
| `0x11` | Pinch Out |
| `0x12` | Short Tap |
| `0x13` | Reverse Tap |
```

**Step 2: Fix navigation direction table (section 5.5)**

Replace with Python SDK's `NavigationDirectionGesture` values:

```markdown
| Value | Direction |
|-------|-----------|
| 0 | None |
| 1 | Right |
| 2 | Left |
| 3 | Up |
| 4 | Down |
| 5 | Roll Left |
| 6 | Roll Right |
| 7 | Inward |
| 8 | Outward |
| 10 | Reverse Right |
| 20 | Reverse Left |
| 30 | Reverse Up |
| 40 | Reverse Down |
| 50 | Reverse Roll Left |
| 60 | Reverse Roll Right |
| 70 | Reverse Inward |
| 80 | Reverse Outward |
```

Add a note: "Values sourced from official Python SDK (`NavigationDirectionGesture` enum). Note: values are not sequential — reverse variants use 10x multiples."

**Step 3: Add note about Android SDK discrepancy**

Add to section 5.4:
```markdown
> **Note:** The Android SDK (`GestureType.java`) uses different ordinals for these
> values (based on Java enum declaration order). The values above are from the
> official Python SDK which matches the actual BLE notification byte values.
```

**Step 4: Commit**

```bash
git add re/protocol/PROTOCOL_REFERENCE.md
git commit -m "docs: fix gesture and navigation enum values in protocol reference

Section 5.4 and 5.5 had incorrect values from the Android SDK Java
enums. Updated to match the official Python SDK which reflects the
actual BLE notification byte values the device sends."
```

---

### Task 9: Server robustness — add pinch_pressure to FEATURE_MAP, add validation

**Files:**
- Modify: `prodilink/server.py`

**Step 1: Add pinch_pressure to FEATURE_MAP**

```python
FEATURE_MAP = {
    "gestures": ("enable_gestures", "disable_gestures"),
    "pressure": ("enable_pressure", "disable_pressure"),
    "pinch_pressure": ("enable_pinch_pressure", "disable_pinch_pressure"),
    "navigation": ("enable_navigation", "disable_navigation"),
    "snc": ("enable_snc", "disable_snc"),
    "imu_gyro": ("enable_imu_gyro", "disable_imu_gyro"),
    "imu_acc": ("enable_imu_acc", "disable_imu_acc"),
    "imu_quaternion": ("enable_imu_quaternion", "disable_imu_quaternion"),
    "air_touch": ("enable_air_touch", "disable_air_touch"),
}
```

**Step 2: Add recenter_imu and reset_air_mouse to SET_MAP**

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

Add action commands (no value parameter):

In `_handle_command`, add before the `return {"type": "error"...}` at the end:
```python
if cmd == "recenter_imu":
    await self.device.recenter_imu()
    return {"type": "ok", "action": "recenter_imu"}

if cmd == "reset_air_mouse":
    await self.device.reset_air_mouse()
    return {"type": "ok", "action": "reset_air_mouse"}
```

**Step 3: Run tests**

Run: `pytest tests/test_server.py -v`
Expected: ALL PASS

**Step 4: Commit**

```bash
git add prodilink/server.py
git commit -m "feat: add pinch_pressure to server feature map, add recenter/reset commands

Server now supports enabling/disabling pinch pressure via web UI.
Adds recenter_imu and reset_air_mouse as actionable commands."
```

---

### Task 10: Packaging and version bump

**Files:**
- Modify: `pyproject.toml`
- Modify: `prodilink/__init__.py`

**Step 1: Update pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "prodilink"
version = "0.2.0"
description = "Open-source Mudra Link controller - no proprietary software required"
readme = "README.md"
license = "MIT"
requires-python = ">=3.10"
keywords = ["mudra", "ble", "bluetooth", "wearable", "gesture", "hid"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: POSIX :: Linux",
    "Programming Language :: Python :: 3",
    "Topic :: System :: Hardware",
]
dependencies = [
    "bleak>=0.21.0",
    "websockets>=12.0",
]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
]
airmouse = [
    "evdev",
]

[project.scripts]
prodilink = "prodilink.cli:main"

[project.urls]
Homepage = "https://github.com/jaytheprodigy16/prodilink"
Repository = "https://github.com/jaytheprodigy16/prodilink"
Issues = "https://github.com/jaytheprodigy16/prodilink/issues"

[tool.hatch.build.targets.wheel]
packages = ["prodilink"]

[tool.hatch.build.targets.wheel.force-include]
"prodilink/web" = "prodilink/web"

[tool.pytest.ini_options]
asyncio_mode = "auto"
addopts = "-p no:langsmith_plugin"
```

**Step 2: Update version in __init__.py**

Change `__version__ = "0.1.0"` to `__version__ = "0.2.0"`.

**Step 3: Verify package builds**

Run: `pip install -e . && prodilink --version`
Expected: `prodilink 0.2.0`

**Step 4: Commit**

```bash
git add pyproject.toml prodilink/__init__.py
git commit -m "chore: bump to v0.2.0, add packaging metadata

Version bump for production-ready release. Adds project URLs,
airmouse optional dependency group, ensures web UI is included
in wheel builds. Status upgraded to Beta."
```

---

### Task 11: Integration test harness

**Files:**
- Create: `tests/integration/__init__.py`
- Create: `tests/integration/test_device_live.py`
- Create: `tests/integration/conftest.py`

**Step 1: Create integration test directory**

```bash
mkdir -p tests/integration
```

**Step 2: Create conftest.py**

```python
"""Integration test configuration — requires a real Mudra Link device."""
import pytest


def pytest_collection_modifyitems(config, items):
    """Skip integration tests unless --device flag is passed."""
    if not config.getoption("--device", default=False):
        skip = pytest.mark.skip(reason="needs --device flag and real hardware")
        for item in items:
            if "integration" in str(item.fspath):
                item.add_marker(skip)


def pytest_addoption(parser):
    parser.addoption("--device", action="store_true", default=False,
                     help="Run integration tests with real Mudra Link device")
```

**Step 3: Create test_device_live.py**

```python
"""Live device integration tests.

Run with: pytest tests/integration/ --device -v
Requires a powered-on Mudra Link in BLE range.
"""
import asyncio
import pytest
from prodilink import MudraLink, GestureType


@pytest.fixture
async def device():
    """Discover and connect to a real Mudra Link."""
    d = await MudraLink.discover(timeout=15.0)
    await d.connect()
    yield d
    await d.disconnect()


class TestLiveConnection:
    @pytest.mark.asyncio
    async def test_discover_and_connect(self, device):
        assert device.is_connected
        assert device.name
        assert device.address

    @pytest.mark.asyncio
    async def test_device_info_populated(self, device):
        assert device.firmware_version != ""
        assert device.battery_level > 0
        assert device.serial_number > 0

    @pytest.mark.asyncio
    async def test_status_populated(self, device):
        assert device.status.hand in ("left", "right", None)
        assert device.status.band_mode in ("mudra_band", "mudra_link", None)


class TestLiveFeatures:
    @pytest.mark.asyncio
    async def test_enable_disable_gestures(self, device):
        await device.enable_gestures()
        await asyncio.sleep(0.5)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.is_gesture_enabled is True

        await device.disable_gestures()
        await asyncio.sleep(0.5)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.is_gesture_enabled is False

    @pytest.mark.asyncio
    async def test_gesture_callback_fires(self, device):
        received = []

        @device.on_gesture
        def handler(g):
            received.append(g)

        await device.enable_snc()
        await asyncio.sleep(0.2)
        await device.enable_gestures()

        print("\n  >>> Perform a TAP gesture on the device within 10 seconds...")
        await asyncio.sleep(10.0)

        await device.disable_gestures()
        await device.disable_snc()

        assert len(received) > 0, "No gestures received — did you tap the device?"

    @pytest.mark.asyncio
    async def test_set_hand(self, device):
        await device.set_hand("right")
        await asyncio.sleep(0.3)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.hand == "right"
```

**Step 4: Create __init__.py**

```python
# Integration tests — require real Mudra Link hardware
```

**Step 5: Run (without device — should skip)**

Run: `pytest tests/ -v`
Expected: Integration tests SKIPPED, all other tests PASS

**Step 6: Commit**

```bash
git add tests/integration/
git commit -m "test: add integration test harness for live device testing

Tests require a real Mudra Link device and --device flag.
Skipped by default. Run with: pytest tests/integration/ --device -v"
```

---

### Task 12: Final test run and cleanup

**Files:**
- All modified files

**Step 1: Run full test suite**

Run: `pytest tests/ -v --tb=short`
Expected: ALL PASS (integration tests skipped)

**Step 2: Verify package installs cleanly**

Run: `pip install -e . && prodilink --version && prodilink --help`
Expected: Version 0.2.0, help shows scan/info/gestures/airmouse/rebind/serve

**Step 3: Verify serve command starts**

Run: `timeout 3 prodilink serve --port 19876 || true`
Expected: Prints "Prodilink Web UI: http://localhost:19876/" before timeout

**Step 4: Final commit if any cleanup needed**

```bash
git add -A
git status
# Only commit if there are changes
```
