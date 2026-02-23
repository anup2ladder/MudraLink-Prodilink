# Production Library + Web UI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Stabilize prodilink into a production-ready library and build a WebSocket-powered web UI that fully replaces the proprietary Mudra Link software.

**Architecture:** Two parallel tracks — Track 1 hardens the library (fix tests, add logging, reconnection, error handling), Track 2 builds a WebSocket server bridge and single-file web UI. Both converge at integration testing.

**Tech Stack:** Python 3.10+, bleak (BLE), websockets (server), vanilla JS/HTML/CSS (frontend)

---

## Track 1: Library Stabilization

### Task 1: Fix Test Infrastructure

**Files:**
- Modify: `pyproject.toml:25-29`
- Test: all files in `tests/`

**Step 1: Run existing tests to see failure mode**

Run: `cd /home/jaytheprodigy16/Desktop/Prodilink && python -m pytest tests/ -v 2>&1 | head -50`
Expected: Failure output showing the dependency or import issue

**Step 2: Fix pyproject.toml dev dependencies**

In `pyproject.toml`, update the dev dependencies section (lines 25-29):

```toml
[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
]
```

If tests fail due to pydantic/langsmith, check for a `conftest.py` or `pytest.ini` that loads the plugin and remove it. If no config file exists, create `pytest.ini`:

```ini
[pytest]
asyncio_mode = auto
```

**Step 3: Run all tests to verify they pass**

Run: `python -m pytest tests/ -v`
Expected: All tests PASS (7 test files, 80+ test methods)

**Step 4: Commit**

```bash
git add pyproject.toml pytest.ini
git commit -m "fix: resolve test infrastructure issues"
```

---

### Task 2: Add Logging Throughout the Library

**Files:**
- Modify: `prodilink/ble.py:1-5` (add import)
- Modify: `prodilink/ble.py:111-137` (connect method)
- Modify: `prodilink/ble.py:168-171` (_dispatch method)
- Modify: `prodilink/device.py:1-5` (add import)
- Modify: `prodilink/device.py:390-420` (_handle_command method)
- Modify: `prodilink/protocol.py:158-217` (parse_command_notification)
- Test: `tests/test_ble.py`, `tests/test_device.py`

**Step 1: Add logging to ble.py**

At top of `prodilink/ble.py`, add after line 4:

```python
import logging

logger = logging.getLogger("prodilink.ble")
```

In `connect()` (line 111), add logging:

```python
async def connect(self, device: BLEDevice):
    """Connect to a Mudra Link device and subscribe to notifications."""
    _ensure_dbus()
    self._device = device
    logger.info("Connecting to %s (%s)", device.name, device.address)
    self._client = BleakClient(
        device,
        disconnected_callback=self._handle_disconnect,
    )
    try:
        await self._client.connect()
        logger.info("BLE connected successfully")
    except Exception as e:
        self._client = None
        logger.error("Connection failed: %s", e)
        raise ConnectionError(
            f"Failed to connect to {device.name or 'device'} "
            f"({device.address}): {e}\n"
            f"Make sure the device is powered on and in range. "
            f"For bonded devices, try: bluetoothctl connect {device.address}"
        ) from e

    for char_uuid in NOTIFY_CHARACTERISTICS:
        try:
            await self._client.start_notify(
                char_uuid,
                lambda sender, data, uuid=char_uuid: self._dispatch(uuid, data),
            )
            logger.debug("Subscribed to %s", char_uuid)
        except Exception:
            logger.debug("Skipped subscription for %s (not available)", char_uuid)
```

In `_dispatch()` (line 168), add trace logging:

```python
def _dispatch(self, char_uuid: str, data: bytearray):
    handler = self._handlers.get(char_uuid)
    if handler:
        logger.debug("Notification on %s: %d bytes", char_uuid[-4:], len(data))
        handler(char_uuid, data)
    else:
        logger.debug("No handler for %s (%d bytes dropped)", char_uuid[-4:], len(data))
```

In `_handle_disconnect()` (line 173):

```python
def _handle_disconnect(self, _client):
    logger.info("Device disconnected")
    if self._on_disconnect:
        self._on_disconnect()
```

**Step 2: Add logging to device.py**

At top of `prodilink/device.py`, add after line 20:

```python
import logging

logger = logging.getLogger("prodilink.device")
```

In `_handle_command()` (line 390), wrap callback dispatch to catch exceptions:

```python
def _handle_command(self, _uuid: str, data: bytearray):
    event_type, payload = parse_command_notification(bytes(data))
    logger.debug("Command event: %s", event_type)
    match event_type:
        case "gesture":
            gesture = payload
            if isinstance(gesture, GestureType) and self._classifier:
                gesture = self._classifier.classify(gesture)
            if isinstance(gesture, GestureType) and gesture == GestureType.TAP:
                self._fire_callback(self._on_button, "press")
            self._fire_callback(self._on_gesture, gesture)
        case "button":
            self._fire_callback(self._on_button, payload)
        case "pressure":
            self._fire_callback(self._on_pressure, payload)
        case "navigation_delta":
            if self._on_nav_delta:
                try:
                    self._on_nav_delta(*payload)
                except Exception:
                    logger.exception("Error in nav_delta callback")
        case "navigation_direction":
            self._fire_callback(self._on_nav_direction, payload)
        case "mapper_data":
            if self._mapper_data_future and not self._mapper_data_future.done():
                self._mapper_data_future.set_result(bytes(data))
            self._fire_callback(self._on_mapper_data, bytes(data))
        case "general_status" | "airmouse_status":
            self.status.update(bytes(data))
        case "unknown":
            logger.warning("Unknown notification: %s", data[:8].hex())
```

Add a `_fire_callback` helper method to MudraLink (after line 385):

```python
def _fire_callback(self, callback, *args):
    """Safely invoke a user callback, logging any exceptions."""
    if callback:
        try:
            callback(*args)
        except Exception:
            logger.exception("Error in user callback %s", callback.__name__ if hasattr(callback, '__name__') else callback)
```

**Step 3: Add logging to protocol.py for unknown notifications**

In `parse_command_notification()` (line 158), the function already returns `("unknown", data)` at line 217. No change needed here — the device.py handler now logs these.

**Step 4: Run tests to verify nothing broke**

Run: `python -m pytest tests/ -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add prodilink/ble.py prodilink/device.py
git commit -m "feat: add structured logging throughout BLE and device layers"
```

---

### Task 3: Add `on_raw_command` Callback for Debugging

**Files:**
- Modify: `prodilink/device.py:60-72` (add callback slot)
- Modify: `prodilink/device.py:157-217` (add decorator)
- Modify: `prodilink/device.py:390-420` (_handle_command, fire before parsing)
- Test: `tests/test_device.py`

**Step 1: Write the failing test**

Add to `tests/test_device.py`:

```python
class TestRawCommandCallback:
    def test_raw_command_fires_before_parse(self):
        d = _make_device()
        raw_received = []
        d.on_raw_command(lambda data: raw_received.append(data))
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x00]))
        assert raw_received == [bytes([0x61, 0x00])]

    def test_raw_command_fires_for_unknown(self):
        d = _make_device()
        raw_received = []
        d.on_raw_command(lambda data: raw_received.append(data))
        d._handle_command(Characteristic.COMMAND, bytearray([0xFF, 0x99]))
        assert raw_received == [bytes([0xFF, 0x99])]
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_device.py::TestRawCommandCallback -v`
Expected: FAIL — `on_raw_command` not found

**Step 3: Implement**

In `prodilink/device.py`, add to `__init__` after line 72:

```python
self._on_raw_command: Optional[Callable] = None
```

Add decorator method after `on_disconnect` (after line 217):

```python
def on_raw_command(self, func: Callable) -> Callable:
    """Register a raw command callback. Fires for every COMMAND notification before parsing."""
    self._on_raw_command = func
    return func
```

At the top of `_handle_command()`, before parsing (line 391):

```python
def _handle_command(self, _uuid: str, data: bytearray):
    self._fire_callback(self._on_raw_command, bytes(data))
    event_type, payload = parse_command_notification(bytes(data))
    # ... rest unchanged
```

**Step 4: Run tests**

Run: `python -m pytest tests/test_device.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prodilink/device.py tests/test_device.py
git commit -m "feat: add on_raw_command callback for debugging"
```

---

### Task 4: Harden BLE Callback Error Handling

The `_dispatch` method in ble.py calls handlers synchronously. If a handler throws, it kills the notification subscription for that characteristic. We need to catch exceptions.

**Files:**
- Modify: `prodilink/ble.py:168-171`
- Test: `tests/test_ble.py`

**Step 1: Write the failing test**

Add to `tests/test_ble.py`:

```python
class TestDispatchErrorHandling:
    def test_exception_in_handler_does_not_propagate(self):
        conn = BleConnection()

        def bad_handler(uuid, data):
            raise ValueError("callback bug")

        conn.on_notify("test-uuid", bad_handler)
        # Should not raise
        conn._dispatch("test-uuid", bytearray([0x01]))

    def test_handler_called_after_error(self):
        conn = BleConnection()
        calls = []

        def flaky_handler(uuid, data):
            calls.append(data)
            if len(calls) == 1:
                raise RuntimeError("first call fails")

        conn.on_notify("test-uuid", flaky_handler)
        conn._dispatch("test-uuid", bytearray([0x01]))
        conn._dispatch("test-uuid", bytearray([0x02]))
        assert len(calls) == 2
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ble.py::TestDispatchErrorHandling -v`
Expected: FAIL — ValueError propagates

**Step 3: Implement**

In `prodilink/ble.py`, update `_dispatch` (line 168):

```python
def _dispatch(self, char_uuid: str, data: bytearray):
    handler = self._handlers.get(char_uuid)
    if handler:
        logger.debug("Notification on %s: %d bytes", char_uuid[-4:], len(data))
        try:
            handler(char_uuid, data)
        except Exception:
            logger.exception("Error in notification handler for %s", char_uuid[-4:])
    else:
        logger.debug("No handler for %s (%d bytes dropped)", char_uuid[-4:], len(data))
```

**Step 4: Run tests**

Run: `python -m pytest tests/test_ble.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prodilink/ble.py tests/test_ble.py
git commit -m "fix: catch exceptions in BLE notification handlers"
```

---

### Task 5: Add Auto-Reconnect to BLE Layer

**Files:**
- Modify: `prodilink/ble.py` (add reconnect logic)
- Test: `tests/test_ble.py`

**Step 1: Write the failing test**

Add to `tests/test_ble.py`:

```python
class TestReconnectConfig:
    def test_default_no_reconnect(self):
        conn = BleConnection()
        assert conn.max_reconnect_attempts == 0

    def test_set_reconnect(self):
        conn = BleConnection(max_reconnect_attempts=3, reconnect_delay=1.0)
        assert conn.max_reconnect_attempts == 3
        assert conn.reconnect_delay == 1.0
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ble.py::TestReconnectConfig -v`
Expected: FAIL — unexpected keyword argument

**Step 3: Implement**

Update `BleConnection.__init__` in `prodilink/ble.py` (line 46):

```python
def __init__(self, max_reconnect_attempts: int = 0, reconnect_delay: float = 2.0):
    self._client: Optional[BleakClient] = None
    self._device: Optional[BLEDevice] = None
    self._handlers: dict[str, NotifyHandler] = {}
    self._on_disconnect: Optional[Callable] = None
    self.max_reconnect_attempts = max_reconnect_attempts
    self.reconnect_delay = reconnect_delay
    self._reconnecting = False
```

Update `_handle_disconnect` (line 173):

```python
def _handle_disconnect(self, _client):
    logger.info("Device disconnected")
    if self.max_reconnect_attempts > 0 and self._device and not self._reconnecting:
        asyncio.ensure_future(self._attempt_reconnect())
    elif self._on_disconnect:
        self._on_disconnect()

async def _attempt_reconnect(self):
    """Try to reconnect to the device."""
    self._reconnecting = True
    for attempt in range(1, self.max_reconnect_attempts + 1):
        logger.info("Reconnect attempt %d/%d", attempt, self.max_reconnect_attempts)
        try:
            await asyncio.sleep(self.reconnect_delay)
            await self.connect(self._device)
            logger.info("Reconnected successfully")
            self._reconnecting = False
            return
        except Exception as e:
            logger.warning("Reconnect attempt %d failed: %s", attempt, e)
    logger.error("All reconnect attempts exhausted")
    self._reconnecting = False
    if self._on_disconnect:
        self._on_disconnect()
```

**Step 4: Run tests**

Run: `python -m pytest tests/test_ble.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prodilink/ble.py tests/test_ble.py
git commit -m "feat: add auto-reconnect with configurable attempts"
```

---

### Task 6: Add `status_dict()` Method to FirmwareStatus

The WebSocket server needs to serialize device status as JSON. Add a method that returns the full status as a dict.

**Files:**
- Modify: `prodilink/status.py:9-112`
- Test: `tests/test_status.py`

**Step 1: Write the failing test**

Add to `tests/test_status.py`:

```python
class TestStatusDict:
    def test_empty_status_dict(self):
        s = FirmwareStatus()
        d = s.to_dict()
        assert isinstance(d, dict)
        assert d["is_gesture_enabled"] is False
        assert d["hand"] == "right"

    def test_populated_status_dict(self):
        s = FirmwareStatus()
        general = [0] * 26
        general[0] = 0x01
        general[13] = 1  # gesture
        general[19] = 1  # snc
        s.update(bytes(general))
        airmouse = [0] * 18
        airmouse[0] = 0x02
        airmouse[9] = 1  # left hand
        airmouse[5] = 1  # keyboard
        s.update(bytes(airmouse))
        d = s.to_dict()
        assert d["is_gesture_enabled"] is True
        assert d["is_snc_enabled"] is True
        assert d["hand"] == "left"
        assert d["mapper_mode"] == "keyboard"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_status.py::TestStatusDict -v`
Expected: FAIL — `to_dict` not found

**Step 3: Implement**

Add to `FirmwareStatus` in `prodilink/status.py`, after line 112:

```python
def to_dict(self) -> dict:
    """Return all status properties as a JSON-serializable dict."""
    return {
        "is_snc_enabled": self.is_snc_enabled,
        "is_acc_enabled": self.is_acc_enabled,
        "is_gyro_enabled": self.is_gyro_enabled,
        "is_quaternion_enabled": self.is_quaternion_enabled,
        "is_navigation_enabled": self.is_navigation_enabled,
        "is_gesture_enabled": self.is_gesture_enabled,
        "is_pressure_enabled": self.is_pressure_enabled,
        "is_pinch_pressure_enabled": self.is_pinch_pressure_enabled,
        "is_air_touch_enabled": self.is_air_touch_enabled,
        "is_nav_to_hid_enabled": self.is_nav_to_hid_enabled,
        "is_nav_to_app_enabled": self.is_nav_to_app_enabled,
        "is_gesture_to_hid_enabled": self.is_gesture_to_hid_enabled,
        "mapper_mode": self.mapper_mode,
        "hand": self.hand,
        "band_mode": self.band_mode,
        "pointer_speed": list(self.pointer_speed),
        "scroll_speed": self.scroll_speed,
        "hid_frequency": self.hid_frequency,
    }
```

**Step 4: Run tests**

Run: `python -m pytest tests/test_status.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prodilink/status.py tests/test_status.py
git commit -m "feat: add to_dict() to FirmwareStatus for JSON serialization"
```

---

### Task 7: Add `info_dict()` Method to MudraLink

The WebSocket server needs a snapshot of device info as a dict.

**Files:**
- Modify: `prodilink/device.py` (add method after `is_connected` property)
- Test: `tests/test_device.py`

**Step 1: Write the failing test**

Add to `tests/test_device.py`:

```python
class TestInfoDict:
    def test_info_dict_keys(self):
        d = _make_device()
        info = d.info_dict()
        assert info["name"] == "Mudra Link Test"
        assert info["address"] == "AA:BB:CC:DD:EE:FF"
        assert info["battery"] == 0
        assert info["is_charging"] is False
        assert info["firmware_version"] == ""
        assert info["serial_number"] == 0
        assert info["is_connected"] is False
        assert "status" in info
        assert isinstance(info["status"], dict)
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_device.py::TestInfoDict -v`
Expected: FAIL — `info_dict` not found

**Step 3: Implement**

Add to `MudraLink` in `prodilink/device.py`, after `is_connected` property (after line 111):

```python
def info_dict(self) -> dict:
    """Return device info as a JSON-serializable dict."""
    return {
        "name": self.name,
        "address": self.address,
        "battery": self.battery_level,
        "is_charging": self.is_charging,
        "firmware_version": self.firmware_version,
        "serial_number": self.serial_number,
        "is_connected": self.is_connected,
        "status": self.status.to_dict(),
    }
```

**Step 4: Run tests**

Run: `python -m pytest tests/test_device.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prodilink/device.py tests/test_device.py
git commit -m "feat: add info_dict() to MudraLink for JSON serialization"
```

---

## Track 2: WebSocket Server + Web UI

### Task 8: Create WebSocket Server Core

**Files:**
- Create: `prodilink/server.py`
- Test: `tests/test_server.py`
- Modify: `pyproject.toml:21-23` (add websockets dependency)

**Step 1: Add websockets dependency**

In `pyproject.toml`, update line 21-23:

```toml
dependencies = [
    "bleak>=0.21.0",
    "websockets>=12.0",
]
```

**Step 2: Write the failing test**

Create `tests/test_server.py`:

```python
"""Tests for prodilink.server - WebSocket bridge."""
import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from prodilink.server import ProdiServer


class TestServerInit:
    def test_default_config(self):
        server = ProdiServer()
        assert server.host == "localhost"
        assert server.port == 8765
        assert server.device is None
        assert server.clients == set()

    def test_custom_config(self):
        server = ProdiServer(host="0.0.0.0", port=9000)
        assert server.host == "0.0.0.0"
        assert server.port == 9000


class TestMessageParsing:
    def test_parse_valid_json(self):
        server = ProdiServer()
        msg = server._parse_message('{"type": "connect"}')
        assert msg == {"type": "connect"}

    def test_parse_invalid_json(self):
        server = ProdiServer()
        msg = server._parse_message("not json")
        assert msg is None

    def test_parse_missing_type(self):
        server = ProdiServer()
        msg = server._parse_message('{"foo": "bar"}')
        assert msg is None


class TestBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_to_multiple_clients(self):
        server = ProdiServer()
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        server.clients = {ws1, ws2}
        await server.broadcast({"type": "test", "value": 42})
        ws1.send.assert_called_once()
        ws2.send.assert_called_once()
        sent = json.loads(ws1.send.call_args[0][0])
        assert sent["type"] == "test"

    @pytest.mark.asyncio
    async def test_broadcast_removes_closed_clients(self):
        server = ProdiServer()
        ws_good = AsyncMock()
        ws_bad = AsyncMock()
        ws_bad.send.side_effect = Exception("closed")
        server.clients = {ws_good, ws_bad}
        await server.broadcast({"type": "test"})
        assert ws_bad not in server.clients


class TestFeatureMapping:
    def test_feature_names_map(self):
        server = ProdiServer()
        assert "gestures" in server.FEATURE_MAP
        assert "pressure" in server.FEATURE_MAP
        assert "navigation" in server.FEATURE_MAP
        assert "snc" in server.FEATURE_MAP
        assert "imu_gyro" in server.FEATURE_MAP
        assert "imu_acc" in server.FEATURE_MAP
        assert "imu_quaternion" in server.FEATURE_MAP
        assert "air_touch" in server.FEATURE_MAP
```

**Step 3: Run test to verify it fails**

Run: `python -m pytest tests/test_server.py -v`
Expected: FAIL — cannot import `ProdiServer`

**Step 4: Implement the server core**

Create `prodilink/server.py`:

```python
"""WebSocket server bridge for Prodilink.

Connects a web browser to a Mudra Link device via WebSocket.
All device events are broadcast as JSON to connected clients.
Client commands are dispatched to the MudraLink API.
"""
import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

import websockets
from websockets.server import serve, WebSocketServerProtocol

from .device import MudraLink
from .ble import BleConnection
from .protocol import GestureType, NavigationDirection, IMUSample

logger = logging.getLogger("prodilink.server")

WEB_DIR = Path(__file__).parent / "web"


class ProdiServer:
    """WebSocket bridge between browser clients and MudraLink device."""

    FEATURE_MAP = {
        "gestures": ("enable_gestures", "disable_gestures"),
        "pressure": ("enable_pressure", "disable_pressure"),
        "navigation": ("enable_navigation", "disable_navigation"),
        "snc": ("enable_snc", "disable_snc"),
        "imu_gyro": ("enable_imu_gyro", "disable_imu_gyro"),
        "imu_acc": ("enable_imu_acc", "disable_imu_acc"),
        "imu_quaternion": ("enable_imu_quaternion", "disable_imu_quaternion"),
        "air_touch": ("enable_air_touch", "disable_air_touch"),
    }

    SET_MAP = {
        "hand": "set_hand",
        "band_mode": "set_band_mode",
        "mapper_mode": "set_mapper_mode",
        "hid_frequency": "set_hid_frequency",
    }

    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.device: Optional[MudraLink] = None
        self.clients: set[WebSocketServerProtocol] = set()
        self.gesture_config: dict = {}

    def _parse_message(self, raw: str) -> Optional[dict]:
        """Parse and validate a JSON message from a client."""
        try:
            msg = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None
        if not isinstance(msg, dict) or "type" not in msg:
            return None
        return msg

    async def broadcast(self, message: dict):
        """Send a JSON message to all connected WebSocket clients."""
        if not self.clients:
            return
        data = json.dumps(message)
        dead = set()
        for ws in self.clients:
            try:
                await ws.send(data)
            except Exception:
                dead.add(ws)
        self.clients -= dead

    def _register_device_callbacks(self):
        """Wire all MudraLink callbacks to WebSocket broadcasts."""
        d = self.device

        @d.on_gesture
        def on_gesture(gesture):
            name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
            asyncio.ensure_future(self.broadcast({"type": "gesture", "value": name}))

        @d.on_pressure
        def on_pressure(value):
            asyncio.ensure_future(self.broadcast({"type": "pressure", "value": round(value, 3)}))

        @d.on_button
        def on_button(state):
            asyncio.ensure_future(self.broadcast({"type": "button", "value": state}))

        @d.on_nav_delta
        def on_nav_delta(dx, dy):
            asyncio.ensure_future(self.broadcast({"type": "nav_delta", "dx": dx, "dy": dy}))

        @d.on_nav_direction
        def on_nav_direction(direction):
            name = direction.name if isinstance(direction, NavigationDirection) else str(direction)
            asyncio.ensure_future(self.broadcast({"type": "nav_direction", "value": name}))

        @d.on_battery_changed
        def on_battery(level):
            asyncio.ensure_future(self.broadcast({"type": "battery", "value": level}))

        @d.on_charging_changed
        def on_charging(state):
            asyncio.ensure_future(self.broadcast({"type": "charging", "value": state}))

        @d.on_imu
        def on_imu(sample: IMUSample):
            asyncio.ensure_future(self.broadcast({
                "type": "imu",
                "ax": sample.ax, "ay": sample.ay, "az": sample.az,
                "gx": sample.gx, "gy": sample.gy, "gz": sample.gz,
            }))

        @d.on_raw_snc
        def on_snc(data):
            asyncio.ensure_future(self.broadcast({"type": "snc", "hex": data.hex()}))

        @d.on_mapper_data
        def on_mapper(data):
            asyncio.ensure_future(self.broadcast({"type": "mapper_data", "hex": data.hex()}))

        @d.on_disconnect
        def on_disconnect():
            self.device = None
            asyncio.ensure_future(self.broadcast({"type": "disconnected"}))

    async def _handle_command(self, msg: dict) -> dict:
        """Process a single client command and return a response."""
        cmd = msg["type"]

        if cmd == "scan":
            devices = await BleConnection.discover(timeout=10.0)
            results = [{"name": d.name or "Unknown", "address": d.address} for d in devices]
            return {"type": "scan_results", "devices": results}

        if cmd == "connect":
            if self.device and self.device.is_connected:
                return {"type": "error", "message": "Already connected"}
            try:
                address = msg.get("address")
                if address:
                    self.device = MudraLink.from_address(address)
                else:
                    self.device = await MudraLink.discover()
                await self.device.connect()
                self._register_device_callbacks()
                await self.device.refresh_status()
                await asyncio.sleep(0.3)
                return {"type": "connected", "info": self.device.info_dict()}
            except Exception as e:
                self.device = None
                return {"type": "error", "message": str(e)}

        if cmd == "disconnect":
            if self.device and self.device.is_connected:
                await self.device.disconnect()
            self.device = None
            return {"type": "disconnected"}

        # All commands below require a connected device
        if not self.device or not self.device.is_connected:
            return {"type": "error", "message": "Not connected"}

        if cmd == "enable":
            feature = msg.get("feature", "")
            if feature in self.FEATURE_MAP:
                method_name = self.FEATURE_MAP[feature][0]
                await getattr(self.device, method_name)()
                return {"type": "ok", "action": f"enabled {feature}"}
            return {"type": "error", "message": f"Unknown feature: {feature}"}

        if cmd == "disable":
            feature = msg.get("feature", "")
            if feature in self.FEATURE_MAP:
                method_name = self.FEATURE_MAP[feature][1]
                await getattr(self.device, method_name)()
                return {"type": "ok", "action": f"disabled {feature}"}
            return {"type": "error", "message": f"Unknown feature: {feature}"}

        if cmd == "set":
            key = msg.get("key", "")
            value = msg.get("value")
            if key == "air_mouse_speed" and isinstance(value, list) and len(value) == 2:
                await self.device.set_air_mouse_speed(value[0], value[1])
                return {"type": "ok", "action": f"set {key}"}
            if key in self.SET_MAP:
                await getattr(self.device, self.SET_MAP[key])(value)
                return {"type": "ok", "action": f"set {key}"}
            return {"type": "error", "message": f"Unknown setting: {key}"}

        if cmd == "refresh_status":
            await self.device.refresh_status()
            await asyncio.sleep(0.3)
            return {"type": "status", "data": self.device.info_dict()}

        if cmd == "get":
            key = msg.get("key", "")
            if key == "hid_mapper":
                mode = msg.get("mode", "mouse")
                try:
                    data = await self.device.get_hid_mapper(mode)
                    return {"type": "mapper_data", "hex": data.hex()}
                except TimeoutError:
                    return {"type": "error", "message": "Mapper data timeout"}

        if cmd == "set_hid_mapping":
            hex_data = msg.get("data", "")
            try:
                data = bytes.fromhex(hex_data)
                await self.device.set_hid_mapping(data)
                return {"type": "ok", "action": "set_hid_mapping"}
            except ValueError:
                return {"type": "error", "message": "Invalid hex data"}

        if cmd == "reset_mapper":
            await self.device.reset_mapper()
            return {"type": "ok", "action": "reset_mapper"}

        if cmd == "enable_gesture_to_hid":
            await self.device.enable_gesture_to_hid()
            return {"type": "ok", "action": "enable_gesture_to_hid"}

        if cmd == "disable_gesture_to_hid":
            await self.device.disable_gesture_to_hid()
            return {"type": "ok", "action": "disable_gesture_to_hid"}

        if cmd == "enable_nav_to_hid":
            await self.device.enable_nav_to_hid()
            return {"type": "ok", "action": "enable_nav_to_hid"}

        if cmd == "disable_nav_to_hid":
            await self.device.disable_nav_to_hid()
            return {"type": "ok", "action": "disable_nav_to_hid"}

        return {"type": "error", "message": f"Unknown command: {cmd}"}

    async def _handle_client(self, websocket: WebSocketServerProtocol):
        """Handle a single WebSocket client connection."""
        self.clients.add(websocket)
        logger.info("Client connected (%d total)", len(self.clients))

        # Send current state if device is connected
        if self.device and self.device.is_connected:
            await websocket.send(json.dumps({
                "type": "connected", "info": self.device.info_dict(),
            }))
        else:
            await websocket.send(json.dumps({"type": "disconnected"}))

        try:
            async for raw in websocket:
                msg = self._parse_message(raw)
                if msg is None:
                    await websocket.send(json.dumps({
                        "type": "error", "message": "Invalid JSON or missing type",
                    }))
                    continue
                try:
                    response = await self._handle_command(msg)
                    await websocket.send(json.dumps(response))
                except Exception as e:
                    logger.exception("Error handling command: %s", msg.get("type"))
                    await websocket.send(json.dumps({
                        "type": "error", "message": str(e),
                    }))
        finally:
            self.clients.discard(websocket)
            logger.info("Client disconnected (%d remaining)", len(self.clients))

    async def _process_request(self, path, request_headers):
        """Handle HTTP requests — serve the web UI for GET /."""
        # websockets 12+ uses a different API; this handles legacy
        if path == "/" or path == "/index.html":
            html_path = WEB_DIR / "index.html"
            if html_path.exists():
                body = html_path.read_bytes()
                return (200, [
                    ("Content-Type", "text/html; charset=utf-8"),
                    ("Content-Length", str(len(body))),
                    ("Cache-Control", "no-cache"),
                ], body)
        return None

    async def run(self):
        """Start the WebSocket server."""
        logger.info("Starting Prodilink server on ws://%s:%d", self.host, self.port)
        async with serve(
            self._handle_client,
            self.host,
            self.port,
            process_request=self._process_request,
        ):
            await asyncio.Future()  # Run forever
```

**Step 5: Run tests**

Run: `python -m pytest tests/test_server.py -v`
Expected: All PASS

**Step 6: Commit**

```bash
git add prodilink/server.py tests/test_server.py pyproject.toml
git commit -m "feat: add WebSocket server bridge for web UI"
```

---

### Task 9: Add `serve` CLI Subcommand

**Files:**
- Modify: `prodilink/cli.py:27-98` (add serve subparser and command)
- Modify: `prodilink/__init__.py` (export ProdiServer)

**Step 1: Add serve subparser to cli.py**

In `prodilink/cli.py`, after the rebind subparser block (after line 84), add:

```python
# serve
serve_p = sub.add_parser("serve", help="Start web UI server")
serve_p.add_argument("--port", type=int, default=8765, help="WebSocket port (default: 8765)")
serve_p.add_argument("--host", default="localhost", help="Bind address (default: localhost)")
```

In `_dispatch()` (line 101), add the serve case:

```python
case "serve":
    await _cmd_serve(args)
```

Add the serve command function:

```python
async def _cmd_serve(args):
    from .server import ProdiServer
    server = ProdiServer(host=args.host, port=args.port)
    print(f"Prodilink Web UI: http://{args.host}:{args.port}/")
    print(f"WebSocket:        ws://{args.host}:{args.port}/")
    print(f"Press Ctrl+C to stop.\n")
    await server.run()
```

**Step 2: Update __init__.py**

Add `ProdiServer` to imports and `__all__` in `prodilink/__init__.py`.

**Step 3: Run existing CLI tests (manual)**

Run: `python -m prodilink serve --help`
Expected: Shows help with --port and --host options

**Step 4: Commit**

```bash
git add prodilink/cli.py prodilink/__init__.py
git commit -m "feat: add 'prodilink serve' CLI command"
```

---

### Task 10: Create Web UI - Shell and Connection Tab

This is the largest task. Build the web UI as a single HTML file with the tab structure, WebSocket connection management, and the Dashboard tab.

**Files:**
- Create: `prodilink/web/index.html`

**Step 1: Create the web directory**

```bash
mkdir -p /home/jaytheprodigy16/Desktop/Prodilink/prodilink/web
```

**Step 2: Build the HTML file**

Create `prodilink/web/index.html` with:

1. **Full CSS** — dark theme, tab navigation, responsive grid, status indicators, toggle switches
2. **Tab shell** — header bar with connection status + device info, 5 tab buttons, 5 tab content areas
3. **Dashboard tab** — event feed (scrolling log), battery indicator, enabled features summary
4. **WebSocket client** — connect/disconnect to `ws://` on same host:port, JSON message send/receive, auto-reconnect on WS drop
5. **Connection flow** — Scan button, device list, connect button, disconnect button

The HTML file should be self-contained (all CSS/JS inline, no external deps).

Key structure:

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Prodilink</title>
    <style>
        /* Dark theme CSS */
        /* Tab navigation */
        /* Status indicators */
        /* Event feed */
        /* Toggle switches */
        /* Responsive grid */
    </style>
</head>
<body>
    <header>
        <!-- Logo, connection status, device info, connect/disconnect buttons -->
    </header>
    <nav class="tabs">
        <!-- Dashboard | Device Control | Live Sensors | Gesture Mapping | HID Mapper -->
    </nav>
    <main>
        <section id="tab-dashboard">
            <!-- Event feed, battery, status overview -->
        </section>
        <section id="tab-control" hidden>
            <!-- Feature toggles, configuration -->
        </section>
        <section id="tab-sensors" hidden>
            <!-- Pressure gauge, IMU plots, nav visualization -->
        </section>
        <section id="tab-gestures" hidden>
            <!-- Gesture binding editor -->
        </section>
        <section id="tab-hid" hidden>
            <!-- HID mapper controls -->
        </section>
    </main>
    <script>
        /* WebSocket client */
        /* Tab switching */
        /* Event dispatching */
        /* UI state management */
    </script>
</body>
</html>
```

Color scheme: background `#0a0a0f`, cards `#12121a`, accent `#00d4aa`, text `#e0e0e0`.

**Step 3: Test manually**

Run: `python -m prodilink serve`
Open: `http://localhost:8765/`
Expected: Dark-themed UI loads, shows "Disconnected" status, tabs are clickable, scan/connect buttons visible

**Step 4: Commit**

```bash
git add prodilink/web/index.html
git commit -m "feat: add web UI shell with dashboard tab and WS client"
```

---

### Task 11: Web UI - Device Control Tab

**Files:**
- Modify: `prodilink/web/index.html` (add Device Control tab content)

**Step 1: Build the Device Control tab**

Inside `#tab-control`, add:

1. **Feature toggles** — styled toggle switches for: gestures, pressure, navigation, SNC, IMU gyro, IMU accelerometer, IMU quaternion, air touch. Each sends `enable`/`disable` WS messages.
2. **Configuration section** — hand selector (left/right), band mode (mudra_band/mudra_link), mapper mode (mouse/keyboard)
3. **Air mouse speed** — X and Y sliders (1-10 range)
4. **Scroll speed** — slider
5. **HID frequency** — slider
6. **Refresh status button** — sends `refresh_status`, updates all toggles/selectors from response

The JavaScript should:
- On toggle change: send `{"type": "enable/disable", "feature": "..."}`
- On config change: send `{"type": "set", "key": "...", "value": "..."}`
- On status response: update all toggle states and selector values to match device

**Step 2: Test manually**

Open web UI, connect to device, verify toggles reflect device state after `refresh_status`.

**Step 3: Commit**

```bash
git add prodilink/web/index.html
git commit -m "feat: add device control tab with feature toggles and config"
```

---

### Task 12: Web UI - Live Sensors Tab

**Files:**
- Modify: `prodilink/web/index.html` (add Live Sensors tab content)

**Step 1: Build the Live Sensors tab**

Inside `#tab-sensors`, add:

1. **Pressure gauge** — CSS arc/bar that fills from 0-100% based on pressure events. Animate smoothly.
2. **IMU line charts** — two `<canvas>` elements:
   - Accelerometer (ax, ay, az) — 3 colored lines on rolling 5-second window
   - Gyroscope (gx, gy, gz) — 3 colored lines on rolling 5-second window
   Canvas rendering: ~30fps requestAnimationFrame, draw from circular buffer.
3. **Navigation delta** — 2D scatter/trail plot showing recent nav_delta events as dots on X/Y grid. Fades over time.
4. **Gesture event log** — scrolling list of recent gesture events with timestamps and directional pinch results.

JavaScript data management:
- Circular buffers for IMU data (300 samples = ~5s at 60Hz)
- Pressure: single value, animate between old and new
- Nav delta: ring buffer of last 100 points with timestamps for fade
- Gesture log: last 50 events

**Step 2: Test manually**

Connect to device, enable IMU/gestures/pressure, verify live data renders in real-time.

**Step 3: Commit**

```bash
git add prodilink/web/index.html
git commit -m "feat: add live sensors tab with pressure gauge, IMU plots, nav viz"
```

---

### Task 13: Web UI - Gesture Mapping Tab

**Files:**
- Modify: `prodilink/web/index.html` (add Gesture Mapping tab content)
- Modify: `prodilink/server.py` (add gesture config commands)

**Step 1: Add gesture config handling to server**

In `prodilink/server.py`, add to `_handle_command()`:

```python
if cmd == "set_gesture_binding":
    gesture = msg.get("gesture", "")
    action = msg.get("action", {})
    self.gesture_config.setdefault("bindings", {})[gesture] = action
    return {"type": "ok", "action": f"set binding for {gesture}"}

if cmd == "get_gesture_config":
    return {"type": "gesture_config", "config": self.gesture_config}

if cmd == "save_gesture_config":
    config_path = Path("gesture_config.json")
    config_path.write_text(json.dumps(self.gesture_config, indent=2))
    return {"type": "ok", "action": "saved gesture config"}

if cmd == "load_gesture_config":
    config_path = Path("gesture_config.json")
    if config_path.exists():
        self.gesture_config = json.loads(config_path.read_text())
        return {"type": "gesture_config", "config": self.gesture_config}
    return {"type": "error", "message": "No gesture_config.json found"}
```

**Step 2: Build the Gesture Mapping tab**

Inside `#tab-gestures`, add:

1. **Gesture list** — one row per gesture type (TAP, DOUBLE_TAP, TWIST, LEFT_PINCH, RIGHT_PINCH, UP_PINCH, DOWN_PINCH, DOUBLE_TWIST, PINCH_ROLL_LEFT, PINCH_ROLL_RIGHT, REVERSE_TAP, SHORT_TAP). Each row shows:
   - Gesture name
   - Current action (or "unbound")
   - Edit button
2. **Action editor** — modal or inline form:
   - Action type dropdown: key, click, type, exec
   - For "key": multi-select key picker with common keys (space, enter, arrows, modifiers, F-keys, letters)
   - For "click": button selector (left, right, middle)
   - For "type": text input
   - For "exec": command input
   - Save / Cancel buttons
3. **Config controls** — Save config, Load config, Import JSON, Export JSON buttons

**Step 3: Test manually**

Open web UI, go to Gesture Mapping tab, add a binding, save, reload page, load config.

**Step 4: Commit**

```bash
git add prodilink/web/index.html prodilink/server.py
git commit -m "feat: add gesture mapping tab with binding editor"
```

---

### Task 14: Web UI - HID Mapper Tab

**Files:**
- Modify: `prodilink/web/index.html` (add HID Mapper tab content)

**Step 1: Build the HID Mapper tab**

Inside `#tab-hid`, add:

1. **Status section** — Current mapper mode (mouse/keyboard), gesture-to-HID enabled (yes/no), nav-to-HID enabled (yes/no)
2. **Toggle buttons** — Enable/disable gesture-to-HID, enable/disable nav-to-HID, set mode mouse, set mode keyboard
3. **Mapper data section**:
   - "Read mapper" button → sends `get` with key `hid_mapper`
   - Hex viewer — displays 122 bytes in formatted hex grid (16 bytes per row)
   - "Write mapper" button → sends `set_hid_mapping` with hex data
   - Editable hex textarea for advanced users
4. **Utility buttons** — Reset to factory, dump to file (download as .bin), load from file (upload .bin)

**Step 2: Test manually**

Connect to device, go to HID tab, read mapper data, verify hex display.

**Step 3: Commit**

```bash
git add prodilink/web/index.html
git commit -m "feat: add HID mapper tab with hex viewer and controls"
```

---

### Task 15: Integration Testing and Polish

**Files:**
- All modified files
- Test: `tests/test_server.py` (add more tests)

**Step 1: Run full test suite**

Run: `python -m pytest tests/ -v`
Expected: All PASS

**Step 2: Manual integration test checklist**

With a real Mudra Link device:

- [ ] `prodilink serve` starts without errors
- [ ] Web UI loads at http://localhost:8765/
- [ ] Scan finds device
- [ ] Connect succeeds, device info displays
- [ ] Dashboard shows live events
- [ ] Feature toggles work (gestures, pressure, nav)
- [ ] Device control settings apply (hand, band mode)
- [ ] Live sensors show real-time data (pressure, IMU, nav)
- [ ] Gesture mapping editor saves/loads config
- [ ] HID mapper reads/writes data
- [ ] Disconnect works cleanly
- [ ] Reconnect works after disconnect
- [ ] Multiple browser tabs see the same events

**Step 3: Fix any issues found during integration**

**Step 4: Final commit**

```bash
git add -A
git commit -m "feat: complete web UI integration and polish"
```

---

### Task 16: Update Package Exports and README

**Files:**
- Modify: `prodilink/__init__.py`
- Modify: `README.md`
- Modify: `CLAUDE.md`

**Step 1: Update __init__.py exports**

Add `ProdiServer` to imports and `__all__`.

**Step 2: Update README**

Add sections:
- Web UI usage: `prodilink serve`
- Web UI features overview
- Screenshot placeholder

**Step 3: Update CLAUDE.md**

Add `prodilink/server.py` and `prodilink/web/` to architecture section.

**Step 4: Commit**

```bash
git add prodilink/__init__.py README.md CLAUDE.md
git commit -m "docs: update README and exports for web UI"
```
