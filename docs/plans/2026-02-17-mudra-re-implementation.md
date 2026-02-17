# Prodilink Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an open-source Python library that communicates with the Mudra Link wristband directly over BLE, bypassing all proprietary software and license requirements.

**Architecture:** Pure Python library built on `bleak` for BLE communication. The BLE protocol has been fully reverse-engineered from the official `mudra-sdk` Python package. Firmware command bytes will be extracted from the Android SDK via `jadx` decompilation. No native libraries needed.

**Tech Stack:** Python 3.10+, bleak (BLE), asyncio

---

## Discovered Protocol Reference

### BLE Services
| Service | UUID |
|---------|------|
| COMMAND_SERVICE | `0000fff0-0000-1000-8000-00805f9b34fb` |
| BATTERY_SERVICE | `0000180f-0000-1000-8000-00805f9b34fb` |
| DFU_SERVICE | `0000fe59-0000-1000-8000-00805f9b34fb` |
| INFORMATION_SERVICE | `0000180a-0000-1000-8000-00805f9b34fb` |

### BLE Characteristics
| Name | UUID | Direction |
|------|------|-----------|
| SNC | `0000fff4-...34fb` | notify |
| IMU | `0000fff5-...34fb` | notify |
| COMMAND | `0000fff1-...34fb` | notify + write |
| LOGGING | `0000fff2-...34fb` | notify |
| MESSAGE | `0000fff6-...34fb` | notify |
| BATTERY | `00002a19-...34fb` | read + notify |
| FIRMWARE_VERSION | `00002a26-...34fb` | read |
| SERIAL_RIGHT | `00002a25-...34fb` | read |
| SERIAL_LEFT | `00002a27-...34fb` | read |
| DFU | `8ec90003-f315-4f60-9fb8-838830daea50` | indicate |
| CHARGING_STATE | `00002a1a-...34fb` | read + notify |

### Command Notification Protocol (byte[0] identifies type)
| byte[0] | Meaning | Payload |
|---------|---------|---------|
| `0x01` | General firmware status | 26+ byte array with feature enable flags |
| `0x02` | Air mouse status | 18+ byte array with HID/navigation config |
| `0x0a` | Stop advertising | byte[1]=0x01 |
| `0x22` | Sample type changed | - |
| `0x59` | Gesture release | byte[1]=0x01 |
| `0x60` | Pressure | byte[1] = 0-100 (divide by 100 for float) |
| `0x61` | Gesture | byte[1]: 0x00=tap, 0x01=dtap, 0x02=twist, 0x03=dtwist |
| `0x63` | Firmware crash | - |
| `0x64` | Navigation delta | bytes[1:4] = signed16 delta_x (LE), signed16 delta_y (LE) |
| `0x65` | Navigation direction | byte[1] = direction enum value |
| `0x93` | Reset fuel gauge | byte[1]=0x00 |
| `0xbb` | Band connection status | byte[1]=0x01 |

### Firmware Status Array (byte[0]=0x01, general status)
| Index | Field |
|-------|-------|
| 2 | quaternion_enabled |
| 3 | acc_enabled |
| 4 | gyro_enabled |
| 12 | navigation_enabled |
| 13 | gesture_enabled |
| 19 | snc_enabled |
| 20 | pinch_pressure_enabled |
| 23 | pressure_enabled |
| 25 | air_touch_enabled |

### Air Mouse Status Array (byte[0]=0x02)
| Index | Field |
|-------|-------|
| 1 | device_mode |
| 2 | nav_to_hid_enabled |
| 3 | nav_to_app_enabled |
| 4 | gesture_to_hid_enabled |
| 5 | mapper_mode (0=mouse, 1=keyboard) |
| 9 | hand (1=left, else right) |
| 10 | pointer_speed_x |
| 11 | pointer_speed_y |
| 14 | hid_frequency |
| 15 | scroll_speed |
| 16 | scroll_direction (1=normal, else reverse) |
| 17 | band_mode (0=mudraBand, 1=mudraLink) |

### Other Parsers
- **Battery**: single byte 0-100
- **Charging**: byte[0] == 0x7b means charging
- **Firmware version**: UTF-8 string
- **Serial number**: right part (hex string -> int) + left part (hex string -> int * 1000000)
- **Navigation delta**: `(byte_high << 8) | byte_low`, if & 0x8000 then subtract 0x10000

---

## Task 1: Initialize project structure and dependencies

**Files:**
- Create: `pyproject.toml`
- Create: `prodilink/__init__.py`
- Create: `.gitignore`
- Create: `CLAUDE.md`

**Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "prodilink"
version = "0.1.0"
description = "Open-source Mudra Link controller - no proprietary software required"
requires-python = ">=3.10"
dependencies = [
    "bleak>=0.21.0",
]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
]
```

**Step 2: Create prodilink/__init__.py**

```python
"""Prodilink - Open-source Mudra Link controller."""
__version__ = "0.1.0"
```

**Step 3: Create .gitignore**

Standard Python gitignore plus `.venv/`, `re/android_sdk/`, `*.aar`.

**Step 4: Create CLAUDE.md**

Project conventions: Python 3.10+, async-first, bleak for BLE, pytest for tests.

**Step 5: Commit**

```bash
git add pyproject.toml prodilink/__init__.py .gitignore CLAUDE.md
git commit -m "feat: initialize Prodilink project structure"
```

---

## Task 2: Extract firmware command bytes from Android SDK

**Files:**
- Create: `tools/extract_android_commands.sh`
- Create: `re/protocol/firmware_commands.md`

**Step 1: Install jadx**

```bash
sudo pacman -S jadx
```

**Step 2: Download the Android SDK .aar**

```bash
mkdir -p re/android_sdk
wget -O re/android_sdk/MudraAndroidSDK.aar \
  "https://github.com/wearable-devices/AndroidSDK/raw/main/MudraAndroidSDK.aar"
```

**Step 3: Decompile with jadx**

```bash
jadx -d re/android_sdk/decompiled re/android_sdk/MudraAndroidSDK.aar
```

**Step 4: Search for firmware command byte arrays**

Look for classes named `FirmwareCommand`, `FirmwareCommands`, or methods like `getCommandBytes`. Search for byte array constants. Specifically grep for patterns like `new byte[]`, `byteArrayOf`, hex patterns.

```bash
grep -rn "FirmwareCommand\|getCommand\|0x0a\|byte\[\]" re/android_sdk/decompiled/ | head -100
```

**Step 5: Document all firmware command bytes**

For each of the 55 firmware commands (op_codes 0-54), document the exact byte array in `re/protocol/firmware_commands.md`.

**Step 6: If jadx doesn't reveal command bytes, try Wine approach**

Write a small Python script that uses Wine + the Windows DLL to call `get_firmware_command()` for each op_code 0-54 and dump the byte arrays.

**Step 7: Commit findings**

```bash
git add re/protocol/firmware_commands.md
git commit -m "docs: document firmware command byte arrays from Android SDK"
```

---

## Task 3: Build the protocol constants module

**Files:**
- Create: `prodilink/protocol.py`
- Create: `tests/test_protocol.py`

**Step 1: Write the failing test**

```python
# tests/test_protocol.py
import pytest
from prodilink.protocol import (
    Service, Characteristic, CommandId,
    GestureType, NavigationDirection,
    parse_command_notification, parse_battery, parse_charging,
    parse_firmware_version, parse_serial_part,
    parse_navigation_delta,
)

def test_service_uuids():
    assert Service.COMMAND == "0000fff0-0000-1000-8000-00805f9b34fb"
    assert Service.BATTERY == "0000180f-0000-1000-8000-00805f9b34fb"

def test_characteristic_uuids():
    assert Characteristic.SNC == "0000fff4-0000-1000-8000-00805f9b34fb"
    assert Characteristic.COMMAND == "0000fff1-0000-1000-8000-00805f9b34fb"

def test_parse_gesture_tap():
    result = parse_command_notification(bytes([0x61, 0x00]))
    assert result == ("gesture", GestureType.TAP)

def test_parse_gesture_double_tap():
    result = parse_command_notification(bytes([0x61, 0x01]))
    assert result == ("gesture", GestureType.DOUBLE_TAP)

def test_parse_pressure():
    result = parse_command_notification(bytes([0x60, 0x32]))
    assert result == ("pressure", 0.50)

def test_parse_navigation_delta():
    # Positive deltas
    result = parse_command_notification(bytes([0x64, 0x0a, 0x00, 0x14, 0x00]))
    assert result == ("navigation_delta", (10, 20))

def test_parse_navigation_delta_negative():
    # Negative delta_x = -10 = 0xFFF6 -> bytes [0xF6, 0xFF]
    result = parse_command_notification(bytes([0x64, 0xF6, 0xFF, 0x14, 0x00]))
    assert result == ("navigation_delta", (-10, 20))

def test_parse_navigation_direction():
    result = parse_command_notification(bytes([0x65, 0x01]))
    assert result == ("navigation_direction", NavigationDirection.RIGHT)

def test_parse_gesture_release():
    result = parse_command_notification(bytes([0x59, 0x01]))
    assert result == ("button", "release")

def test_parse_battery():
    assert parse_battery(bytes([0x42])) == 66

def test_parse_charging():
    assert parse_charging(bytes([0x7b])) == True
    assert parse_charging(bytes([0x00])) == False

def test_parse_firmware_version():
    assert parse_firmware_version(b"1.2.3") == "1.2.3"

def test_parse_serial_right():
    assert parse_serial_part(b"00FF", "right") == 0xFF

def test_parse_serial_left():
    assert parse_serial_part(b"0001", "left") == 1000000
```

**Step 2: Run test to verify it fails**

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
```

Expected: FAIL (module not found)

**Step 3: Write prodilink/protocol.py**

```python
"""BLE protocol constants and packet parsers for Mudra Link."""
from enum import IntEnum, Enum


class Service:
    """Mudra BLE GATT service UUIDs."""
    COMMAND = "0000fff0-0000-1000-8000-00805f9b34fb"
    BATTERY = "0000180f-0000-1000-8000-00805f9b34fb"
    DFU = "0000fe59-0000-1000-8000-00805f9b34fb"
    INFORMATION = "0000180a-0000-1000-8000-00805f9b34fb"


class Characteristic:
    """Mudra BLE GATT characteristic UUIDs."""
    SNC = "0000fff4-0000-1000-8000-00805f9b34fb"
    IMU = "0000fff5-0000-1000-8000-00805f9b34fb"
    COMMAND = "0000fff1-0000-1000-8000-00805f9b34fb"
    LOGGING = "0000fff2-0000-1000-8000-00805f9b34fb"
    MESSAGE = "0000fff6-0000-1000-8000-00805f9b34fb"
    BATTERY = "00002a19-0000-1000-8000-00805f9b34fb"
    FIRMWARE_VERSION = "00002a26-0000-1000-8000-00805f9b34fb"
    SERIAL_RIGHT = "00002a25-0000-1000-8000-00805f9b34fb"
    SERIAL_LEFT = "00002a27-0000-1000-8000-00805f9b34fb"
    DFU = "8ec90003-f315-4f60-9fb8-838830daea50"
    CHARGING_STATE = "00002a1a-0000-1000-8000-00805f9b34fb"


class GestureType(IntEnum):
    TAP = 0x00
    DOUBLE_TAP = 0x01
    TWIST = 0x02
    DOUBLE_TWIST = 0x03
    LEFT_PINCH = 0x04
    RIGHT_PINCH = 0x05
    UP_PINCH = 0x06
    DOWN_PINCH = 0x07
    REVERSE_LEFT_PINCH = 0x08
    REVERSE_RIGHT_PINCH = 0x09
    REVERSE_UP_PINCH = 0x0A
    REVERSE_DOWN_PINCH = 0x0B
    REVERSE_PINCH = 0x0C
    REVERSE_DOUBLE_TAP = 0x0D
    PINCH_ROLL_LEFT = 0x0E
    PINCH_ROLL_RIGHT = 0x0F
    PINCH_IN = 0x10
    PINCH_OUT = 0x11
    SHORT_TAP = 0x12
    REVERSE_TAP = 0x13


class NavigationDirection(IntEnum):
    NONE = 0
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4
    ROLL_LEFT = 5
    ROLL_RIGHT = 6
    INWARD = 7
    OUTWARD = 8
    REVERSE_RIGHT = 10
    REVERSE_LEFT = 20
    REVERSE_UP = 30
    REVERSE_DOWN = 40
    REVERSE_ROLL_LEFT = 50
    REVERSE_ROLL_RIGHT = 60
    REVERSE_INWARD = 70
    REVERSE_OUTWARD = 80


class CommandId(IntEnum):
    """Firmware command op_codes. Byte arrays from Task 2."""
    ENABLE_SNC = 0
    DISABLE_SNC = 1
    GET_SERIAL = 2
    ENABLE_IMU_NORM = 3
    DISABLE_IMU_NORM = 4
    ENABLE_IMU_QUATERNION = 5
    DISABLE_IMU_QUATERNION = 6
    ENABLE_IMU_GYRO = 7
    DISABLE_IMU_GYRO = 8
    ENABLE_IMU_ACC_RAW = 9
    DISABLE_IMU_ACC_RAW = 10
    GET_FIRMWARE_VERSION = 11
    ENABLE_GESTURE = 16
    DISABLE_GESTURE = 17
    ENABLE_PRESSURE = 18
    DISABLE_PRESSURE = 19
    ENABLE_NAVIGATION = 20
    DISABLE_NAVIGATION = 21
    ENABLE_AIR_TOUCH = 22
    DISABLE_AIR_TOUCH = 23
    GET_GENERAL_STATUS = 24
    GET_AIRMOUSE_STATUS = 25
    SET_FIRMWARE_OUTPUT = 28
    SET_BAND_MODE = 30
    STOP_ADVERTISING = 37
    HAND_TYPE = 40
    SHIPPING_MODE = 42
    ENTER_DFU = 47
    ENABLE_PINCH_PRESSURE = 53
    DISABLE_PINCH_PRESSURE = 54


class FirmwareTarget(IntEnum):
    NAVIGATION_TO_APP = 0
    NAVIGATION_TO_HID = 1
    GESTURE_TO_HID = 2


class HandType(IntEnum):
    LEFT = 0
    RIGHT = 1


class BandMode(IntEnum):
    MUDRA_BAND = 0
    MUDRA_LINK = 1


# --- Firmware Status Indexes ---

class GeneralStatusIndex:
    QUATERNION = 2
    ACC = 3
    GYRO = 4
    NAVIGATION = 12
    GESTURE = 13
    SNC = 19
    PINCH_PRESSURE = 20
    PRESSURE = 23
    AIR_TOUCH = 25

class AirMouseStatusIndex:
    DEVICE_MODE = 1
    NAV_TO_HID = 2
    NAV_TO_APP = 3
    GESTURE_TO_HID = 4
    MAPPER_MODE = 5
    HAND = 9
    POINTER_SPEED_X = 10
    POINTER_SPEED_Y = 11
    HID_FREQUENCY = 14
    SCROLL_SPEED = 15
    SCROLL_DIRECTION = 16
    BAND_MODE = 17


CHARGING_TRUE = 0x7B


def _signed16(low: int, high: int) -> int:
    value = (high << 8) | low
    if value & 0x8000:
        value -= 0x10000
    return value


def parse_command_notification(data: bytes) -> tuple:
    """Parse a notification from the COMMAND characteristic.

    Returns (event_type, payload) tuple.
    """
    if len(data) < 1:
        return ("unknown", data)

    tag = data[0]

    # Gesture release
    if len(data) >= 2 and data[0] == 0x59 and data[1] == 0x01:
        return ("button", "release")

    # Gestures
    if tag == 0x61 and len(data) >= 2:
        gesture = GestureType(data[1])
        if gesture == GestureType.TAP:
            return ("gesture", gesture)  # also triggers button press
        return ("gesture", gesture)

    # Pressure
    if tag == 0x60 and len(data) >= 2:
        return ("pressure", data[1] / 100.0)

    # Navigation delta
    if tag == 0x64 and len(data) >= 5:
        dx = _signed16(data[1], data[2])
        dy = _signed16(data[3], data[4])
        return ("navigation_delta", (dx, dy))

    # Navigation direction
    if tag == 0x65 and len(data) >= 2:
        try:
            direction = NavigationDirection(data[1])
        except ValueError:
            direction = NavigationDirection.NONE
        return ("navigation_direction", direction)

    # Firmware status
    if tag in (0x01, 0x02):
        return ("firmware_status", list(data))

    # Stop advertising
    if len(data) >= 2 and data[0] == 0x0a and data[1] == 0x01:
        return ("stop_advertising", None)

    # Firmware crash
    if tag == 0x63:
        return ("firmware_crash", None)

    # Sample type changed
    if tag == 0x22:
        return ("sample_type_changed", None)

    # Band connection status
    if len(data) >= 2 and data[0] == 0xbb and data[1] == 0x01:
        return ("band_connection_status", None)

    # Mapper updated (122 byte packet starting with 0x03)
    if tag == 0x03 and len(data) == 122:
        return ("mapper_updated", data)

    # Reset fuel gauge
    if len(data) >= 2 and data[0] == 0x93 and data[1] == 0x00:
        return ("reset_fuel_gauge", None)

    return ("unknown", data)


def parse_battery(data: bytes) -> int:
    return data[0] if data else 0


def parse_charging(data: bytes) -> bool:
    return data[0] == CHARGING_TRUE if data else False


def parse_firmware_version(data: bytes) -> str:
    return data.decode("utf-8", errors="ignore")


def parse_serial_part(data: bytes, side: str) -> int:
    try:
        hex_str = data.decode("utf-8", errors="ignore")
        value = int(hex_str, 16)
    except (ValueError, UnicodeDecodeError):
        value = 0
    if side == "left":
        return value * 1_000_000
    return value
```

**Step 4: Run tests**

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
```

Expected: ALL PASS

**Step 5: Commit**

```bash
git add prodilink/protocol.py tests/test_protocol.py
git commit -m "feat: add BLE protocol constants and packet parsers"
```

---

## Task 4: Build the BLE connection layer

**Files:**
- Create: `prodilink/ble.py`
- Create: `tests/test_ble.py`

**Step 1: Write the failing test**

```python
# tests/test_ble.py
import pytest
from prodilink.ble import BleConnection
from prodilink.protocol import Characteristic

def test_ble_connection_init():
    conn = BleConnection.__new__(BleConnection)
    assert conn is not None

def test_known_characteristics():
    """All Mudra characteristics should be in the subscription list."""
    expected = {
        Characteristic.SNC,
        Characteristic.IMU,
        Characteristic.COMMAND,
        Characteristic.LOGGING,
        Characteristic.MESSAGE,
        Characteristic.BATTERY,
        Characteristic.CHARGING_STATE,
    }
    from prodilink.ble import NOTIFY_CHARACTERISTICS
    assert expected == set(NOTIFY_CHARACTERISTICS)
```

**Step 2: Run test to verify it fails**

```bash
.venv/bin/python -m pytest tests/test_ble.py -v
```

**Step 3: Write prodilink/ble.py**

```python
"""Low-level BLE connection management for Mudra Link."""
import asyncio
from typing import Callable, Optional
from bleak import BleakScanner, BleakClient
from bleak.backends.device import BLEDevice

from .protocol import Characteristic

NOTIFY_CHARACTERISTICS = [
    Characteristic.SNC,
    Characteristic.IMU,
    Characteristic.COMMAND,
    Characteristic.LOGGING,
    Characteristic.MESSAGE,
    Characteristic.BATTERY,
    Characteristic.CHARGING_STATE,
]

READ_CHARACTERISTICS = [
    Characteristic.BATTERY,
    Characteristic.FIRMWARE_VERSION,
    Characteristic.SERIAL_RIGHT,
    Characteristic.SERIAL_LEFT,
    Characteristic.CHARGING_STATE,
]

NotifyHandler = Callable[[str, bytearray], None]


class BleConnection:
    """Manages BLE connection to a Mudra Link device."""

    def __init__(self):
        self._client: Optional[BleakClient] = None
        self._device: Optional[BLEDevice] = None
        self._handlers: dict[str, NotifyHandler] = {}
        self._on_disconnect: Optional[Callable] = None

    @staticmethod
    async def scan(timeout: float = 10.0) -> list[BLEDevice]:
        """Scan for Mudra devices."""
        devices = []
        def callback(device: BLEDevice, _adv_data):
            if device.name and "Mudra" in device.name:
                if device.address not in [d.address for d in devices]:
                    devices.append(device)
        scanner = BleakScanner(detection_callback=callback)
        await scanner.start()
        await asyncio.sleep(timeout)
        await scanner.stop()
        return devices

    async def connect(self, device: BLEDevice):
        """Connect to a Mudra Link device."""
        self._device = device
        self._client = BleakClient(
            device,
            disconnected_callback=self._handle_disconnect,
        )
        await self._client.connect()
        # Subscribe to notifications
        for char_uuid in NOTIFY_CHARACTERISTICS:
            try:
                await self._client.start_notify(
                    char_uuid,
                    lambda sender, data, uuid=char_uuid: self._dispatch(uuid, data),
                )
            except Exception:
                pass  # Characteristic might not exist on this device

    async def disconnect(self):
        """Disconnect from the device."""
        if self._client and self._client.is_connected:
            await self._client.disconnect()
        self._client = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    def on_notify(self, char_uuid: str, handler: NotifyHandler):
        """Register a handler for notifications on a characteristic."""
        self._handlers[char_uuid] = handler

    def set_on_disconnect(self, callback: Callable):
        self._on_disconnect = callback

    async def read(self, char_uuid: str) -> bytes:
        """Read a characteristic value."""
        if not self._client:
            raise RuntimeError("Not connected")
        return await self._client.read_gatt_char(char_uuid)

    async def write(self, char_uuid: str, data: bytes):
        """Write to a characteristic."""
        if not self._client:
            raise RuntimeError("Not connected")
        await self._client.write_gatt_char(char_uuid, data)

    def _dispatch(self, char_uuid: str, data: bytearray):
        handler = self._handlers.get(char_uuid)
        if handler:
            handler(char_uuid, data)

    def _handle_disconnect(self, _client):
        if self._on_disconnect:
            self._on_disconnect()
```

**Step 4: Run tests**

```bash
.venv/bin/python -m pytest tests/test_ble.py -v
```

**Step 5: Commit**

```bash
git add prodilink/ble.py tests/test_ble.py
git commit -m "feat: add BLE connection layer"
```

---

## Task 5: Build the firmware status parser

**Files:**
- Create: `prodilink/status.py`
- Create: `tests/test_status.py`

**Step 1: Write the failing test**

```python
# tests/test_status.py
import pytest
from prodilink.status import FirmwareStatus

def test_general_status_parsing():
    # Build a 26-byte general status packet
    data = [0] * 26
    data[0] = 0x01  # general status identifier
    data[12] = 1    # navigation enabled
    data[13] = 1    # gesture enabled
    data[19] = 0    # snc disabled
    data[23] = 1    # pressure enabled

    status = FirmwareStatus()
    status.update(bytes(data))

    assert status.is_navigation_enabled == True
    assert status.is_gesture_enabled == True
    assert status.is_snc_enabled == False
    assert status.is_pressure_enabled == True

def test_airmouse_status_parsing():
    data = [0] * 18
    data[0] = 0x02  # air mouse status identifier
    data[2] = 1     # nav to HID
    data[3] = 0     # nav to app
    data[5] = 1     # keyboard mapper
    data[9] = 1     # left hand
    data[17] = 1    # mudraLink mode

    status = FirmwareStatus()
    status.update(bytes(data))

    assert status.is_nav_to_hid_enabled == True
    assert status.is_nav_to_app_enabled == False
    assert status.mapper_mode == "keyboard"
    assert status.hand == "left"
    assert status.band_mode == "mudra_link"
```

**Step 2: Run test to verify it fails**

```bash
.venv/bin/python -m pytest tests/test_status.py -v
```

**Step 3: Write prodilink/status.py**

```python
"""Firmware status parser for Mudra Link."""
from .protocol import GeneralStatusIndex as GI, AirMouseStatusIndex as AI


class FirmwareStatus:
    """Tracks the device's firmware configuration state."""

    def __init__(self):
        self._general: list[int] | None = None
        self._airmouse: list[int] | None = None

    def update(self, data: bytes):
        d = list(data)
        if not d:
            return
        if d[0] == 0x01:
            self._general = d
        elif d[0] == 0x02:
            self._airmouse = d

    def _g(self, idx: int) -> bool:
        return bool(self._general and len(self._general) > idx and self._general[idx] == 1)

    def _a(self, idx: int) -> int | None:
        if self._airmouse and len(self._airmouse) > idx:
            return self._airmouse[idx]
        return None

    # General status properties
    is_snc_enabled = property(lambda s: s._g(GI.SNC))
    is_acc_enabled = property(lambda s: s._g(GI.ACC))
    is_gyro_enabled = property(lambda s: s._g(GI.GYRO))
    is_quaternion_enabled = property(lambda s: s._g(GI.QUATERNION))
    is_navigation_enabled = property(lambda s: s._g(GI.NAVIGATION))
    is_gesture_enabled = property(lambda s: s._g(GI.GESTURE))
    is_pressure_enabled = property(lambda s: s._g(GI.PRESSURE))
    is_pinch_pressure_enabled = property(lambda s: s._g(GI.PINCH_PRESSURE))
    is_air_touch_enabled = property(lambda s: s._g(GI.AIR_TOUCH))

    # Air mouse status properties
    is_nav_to_hid_enabled = property(lambda s: s._a(AI.NAV_TO_HID) == 1)
    is_nav_to_app_enabled = property(lambda s: s._a(AI.NAV_TO_APP) == 1)
    is_gesture_to_hid_enabled = property(lambda s: s._a(AI.GESTURE_TO_HID) == 1)

    @property
    def mapper_mode(self) -> str:
        v = self._a(AI.MAPPER_MODE)
        return "keyboard" if v == 1 else "mouse"

    @property
    def hand(self) -> str:
        v = self._a(AI.HAND)
        return "left" if v == 1 else "right"

    @property
    def band_mode(self) -> str:
        v = self._a(AI.BAND_MODE)
        return "mudra_link" if v == 1 else "mudra_band"

    @property
    def pointer_speed(self) -> tuple[int, int]:
        return (self._a(AI.POINTER_SPEED_X) or 0, self._a(AI.POINTER_SPEED_Y) or 0)

    @property
    def scroll_speed(self) -> int | None:
        return self._a(AI.SCROLL_SPEED)

    @property
    def hid_frequency(self) -> int | None:
        return self._a(AI.HID_FREQUENCY)
```

**Step 4: Run tests**

```bash
.venv/bin/python -m pytest tests/test_status.py -v
```

**Step 5: Commit**

```bash
git add prodilink/status.py tests/test_status.py
git commit -m "feat: add firmware status parser"
```

---

## Task 6: Build the firmware command builder

**Files:**
- Create: `prodilink/commands.py`
- Create: `tests/test_commands.py`

**Depends on:** Task 2 (firmware command bytes extracted)

**Step 1: Write the failing test**

```python
# tests/test_commands.py
import pytest
from prodilink.commands import CommandBuilder

def test_build_set_firmware_target():
    # navigation_to_hid = target 1, active = True
    cmd = CommandBuilder.set_firmware_target(1, True)
    assert isinstance(cmd, bytes)
    assert len(cmd) >= 3
    assert cmd[1] == 1  # target
    assert cmd[2] == 1  # active

def test_build_set_hand_left():
    cmd = CommandBuilder.set_hand(0)  # left
    assert isinstance(cmd, bytes)
    assert cmd[1] == 0

def test_build_enable_snc():
    cmd = CommandBuilder.enable_snc()
    assert isinstance(cmd, bytes)
    assert len(cmd) >= 1

def test_build_disable_snc():
    cmd = CommandBuilder.disable_snc()
    assert isinstance(cmd, bytes)
```

**Step 2: Run test to verify it fails**

**Step 3: Write prodilink/commands.py**

This module will contain the firmware command byte arrays discovered in Task 2. The exact byte patterns will be filled in after decompiling the Android SDK.

```python
"""Firmware command builder for Mudra Link.

Command byte arrays were extracted from the Android SDK via jadx decompilation.
"""

# COMMAND_TABLE maps op_code -> base byte array
# These will be populated from Task 2 findings.
# Format: each entry is the raw bytes to write to the COMMAND characteristic.
COMMAND_TABLE: dict[int, bytes] = {
    # TODO: Fill from Task 2 Android SDK decompilation
    # 0: bytes([...]),   # enableSnc
    # 1: bytes([...]),   # disableSnc
    # etc.
}


class CommandBuilder:
    """Builds firmware command byte arrays for writing to the COMMAND characteristic."""

    @staticmethod
    def _get_cmd(op_code: int) -> bytearray:
        base = COMMAND_TABLE.get(op_code)
        if base is None:
            raise ValueError(f"Unknown command op_code: {op_code}")
        return bytearray(base)

    @staticmethod
    def enable_snc() -> bytes:
        return bytes(CommandBuilder._get_cmd(0))

    @staticmethod
    def disable_snc() -> bytes:
        return bytes(CommandBuilder._get_cmd(1))

    @staticmethod
    def enable_gesture() -> bytes:
        return bytes(CommandBuilder._get_cmd(16))

    @staticmethod
    def disable_gesture() -> bytes:
        return bytes(CommandBuilder._get_cmd(17))

    @staticmethod
    def enable_pressure() -> bytes:
        return bytes(CommandBuilder._get_cmd(18))

    @staticmethod
    def disable_pressure() -> bytes:
        return bytes(CommandBuilder._get_cmd(19))

    @staticmethod
    def enable_navigation() -> bytes:
        return bytes(CommandBuilder._get_cmd(20))

    @staticmethod
    def disable_navigation() -> bytes:
        return bytes(CommandBuilder._get_cmd(21))

    @staticmethod
    def enable_imu_gyro() -> bytes:
        return bytes(CommandBuilder._get_cmd(7))

    @staticmethod
    def disable_imu_gyro() -> bytes:
        return bytes(CommandBuilder._get_cmd(8))

    @staticmethod
    def enable_imu_acc() -> bytes:
        return bytes(CommandBuilder._get_cmd(9))

    @staticmethod
    def disable_imu_acc() -> bytes:
        return bytes(CommandBuilder._get_cmd(10))

    @staticmethod
    def set_firmware_target(target: int, active: bool) -> bytes:
        cmd = CommandBuilder._get_cmd(28)
        cmd[1] = target
        cmd[2] = int(active)
        return bytes(cmd)

    @staticmethod
    def set_hand(hand: int) -> bytes:
        cmd = CommandBuilder._get_cmd(40)
        cmd[1] = hand
        return bytes(cmd)

    @staticmethod
    def set_band_mode(mode: int) -> bytes:
        cmd = CommandBuilder._get_cmd(30)
        cmd[1] = mode
        return bytes(cmd)

    @staticmethod
    def get_general_status() -> bytes:
        return bytes(CommandBuilder._get_cmd(24))

    @staticmethod
    def get_airmouse_status() -> bytes:
        return bytes(CommandBuilder._get_cmd(25))

    @staticmethod
    def enter_dfu() -> bytes:
        return bytes(CommandBuilder._get_cmd(47))
```

**Step 4: Run tests (will pass once COMMAND_TABLE is populated from Task 2)**

**Step 5: Commit**

```bash
git add prodilink/commands.py tests/test_commands.py
git commit -m "feat: add firmware command builder (pending command bytes)"
```

---

## Task 7: Build the high-level MudraLink device class

**Files:**
- Create: `prodilink/device.py`
- Modify: `prodilink/__init__.py`

**Step 1: Write prodilink/device.py**

```python
"""High-level MudraLink device interface."""
import asyncio
from typing import Callable, Optional
from bleak.backends.device import BLEDevice

from .ble import BleConnection
from .protocol import (
    Characteristic, GestureType, NavigationDirection,
    parse_command_notification, parse_battery, parse_charging,
    parse_firmware_version, parse_serial_part,
)
from .status import FirmwareStatus
from .commands import CommandBuilder


class MudraLink:
    """Open-source controller for the Mudra Link wristband.

    Usage:
        device = await MudraLink.discover()
        await device.connect()

        @device.on_gesture
        def handle(gesture):
            print(gesture)

        await device.stream()
    """

    def __init__(self, ble_device: BLEDevice):
        self._ble_device = ble_device
        self._conn = BleConnection()
        self.status = FirmwareStatus()

        # Device info
        self.battery_level: int = 0
        self.is_charging: bool = False
        self.firmware_version: str = ""
        self.serial_number: int = 0
        self._serial_right: int = 0
        self._serial_left: int = 0

        # Callbacks
        self._on_gesture: Optional[Callable] = None
        self._on_pressure: Optional[Callable] = None
        self._on_button: Optional[Callable] = None
        self._on_nav_delta: Optional[Callable] = None
        self._on_nav_direction: Optional[Callable] = None
        self._on_battery: Optional[Callable] = None
        self._on_charging: Optional[Callable] = None
        self._on_raw_snc: Optional[Callable] = None
        self._on_raw_imu: Optional[Callable] = None
        self._on_disconnect: Optional[Callable] = None

    @staticmethod
    async def discover(timeout: float = 10.0) -> "MudraLink":
        """Scan for and return the first Mudra Link device found."""
        devices = await BleConnection.scan(timeout)
        if not devices:
            raise RuntimeError("No Mudra Link devices found")
        return MudraLink(devices[0])

    @staticmethod
    async def discover_all(timeout: float = 10.0) -> list["MudraLink"]:
        """Scan for all Mudra Link devices."""
        devices = await BleConnection.scan(timeout)
        return [MudraLink(d) for d in devices]

    @property
    def name(self) -> str:
        return self._ble_device.name or "Unknown"

    @property
    def address(self) -> str:
        return self._ble_device.address

    @property
    def is_connected(self) -> bool:
        return self._conn.is_connected

    async def connect(self):
        """Connect to the device and subscribe to notifications."""
        await self._conn.connect(self._ble_device)
        self._conn.set_on_disconnect(self._handle_disconnect)

        # Register notification handlers
        self._conn.on_notify(Characteristic.COMMAND, self._handle_command)
        self._conn.on_notify(Characteristic.BATTERY, self._handle_battery)
        self._conn.on_notify(Characteristic.CHARGING_STATE, self._handle_charging)
        self._conn.on_notify(Characteristic.SNC, self._handle_snc)
        self._conn.on_notify(Characteristic.IMU, self._handle_imu)

        # Read initial values
        await self._read_device_info()

    async def disconnect(self):
        await self._conn.disconnect()

    async def _read_device_info(self):
        """Read battery, firmware version, serial number, charging state."""
        try:
            data = await self._conn.read(Characteristic.BATTERY)
            self.battery_level = parse_battery(data)
        except Exception:
            pass
        try:
            data = await self._conn.read(Characteristic.CHARGING_STATE)
            self.is_charging = parse_charging(data)
        except Exception:
            pass
        try:
            data = await self._conn.read(Characteristic.FIRMWARE_VERSION)
            self.firmware_version = parse_firmware_version(data)
        except Exception:
            pass
        try:
            data = await self._conn.read(Characteristic.SERIAL_RIGHT)
            self._serial_right = parse_serial_part(data, "right")
        except Exception:
            pass
        try:
            data = await self._conn.read(Characteristic.SERIAL_LEFT)
            self._serial_left = parse_serial_part(data, "left")
        except Exception:
            pass
        self.serial_number = self._serial_left + self._serial_right

    # --- Decorator-based callback registration ---

    def on_gesture(self, func):
        self._on_gesture = func
        return func

    def on_pressure(self, func):
        self._on_pressure = func
        return func

    def on_button(self, func):
        self._on_button = func
        return func

    def on_nav_delta(self, func):
        self._on_nav_delta = func
        return func

    def on_nav_direction(self, func):
        self._on_nav_direction = func
        return func

    def on_battery_changed(self, func):
        self._on_battery = func
        return func

    def on_charging_changed(self, func):
        self._on_charging = func
        return func

    def on_raw_snc(self, func):
        self._on_raw_snc = func
        return func

    def on_raw_imu(self, func):
        self._on_raw_imu = func
        return func

    def on_disconnect(self, func):
        self._on_disconnect = func
        return func

    # --- Configuration commands ---

    async def enable_gestures(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_gesture())

    async def disable_gestures(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.disable_gesture())

    async def enable_pressure(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_pressure())

    async def disable_pressure(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.disable_pressure())

    async def enable_navigation(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_navigation())

    async def disable_navigation(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.disable_navigation())

    async def enable_snc(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_snc())

    async def disable_snc(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.disable_snc())

    async def enable_imu_gyro(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_imu_gyro())

    async def enable_imu_acc(self):
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.enable_imu_acc())

    async def set_hand(self, hand: str):
        h = 0 if hand == "left" else 1
        await self._conn.write(Characteristic.COMMAND, CommandBuilder.set_hand(h))

    async def set_firmware_target(self, target: str, active: bool):
        targets = {"nav_to_app": 0, "nav_to_hid": 1, "gesture_to_hid": 2}
        await self._conn.write(
            Characteristic.COMMAND,
            CommandBuilder.set_firmware_target(targets[target], active),
        )

    # --- Stream ---

    async def stream(self):
        """Block and process events until disconnected."""
        while self.is_connected:
            await asyncio.sleep(0.1)

    # --- Internal notification handlers ---

    def _handle_command(self, _uuid: str, data: bytearray):
        event_type, payload = parse_command_notification(bytes(data))
        match event_type:
            case "gesture":
                if payload == GestureType.TAP and self._on_button:
                    self._on_button("press")
                if self._on_gesture:
                    self._on_gesture(payload)
            case "button":
                if self._on_button:
                    self._on_button(payload)
            case "pressure":
                if self._on_pressure:
                    self._on_pressure(payload)
            case "navigation_delta":
                if self._on_nav_delta:
                    self._on_nav_delta(*payload)
            case "navigation_direction":
                if self._on_nav_direction:
                    self._on_nav_direction(payload)
            case "firmware_status":
                self.status.update(bytes(data))

    def _handle_battery(self, _uuid: str, data: bytearray):
        self.battery_level = parse_battery(bytes(data))
        if self._on_battery:
            self._on_battery(self.battery_level)

    def _handle_charging(self, _uuid: str, data: bytearray):
        self.is_charging = parse_charging(bytes(data))
        if self._on_charging:
            self._on_charging(self.is_charging)

    def _handle_snc(self, _uuid: str, data: bytearray):
        if self._on_raw_snc:
            self._on_raw_snc(bytes(data))

    def _handle_imu(self, _uuid: str, data: bytearray):
        if self._on_raw_imu:
            self._on_raw_imu(bytes(data))

    def _handle_disconnect(self):
        if self._on_disconnect:
            self._on_disconnect()
```

**Step 2: Update prodilink/__init__.py**

```python
"""Prodilink - Open-source Mudra Link controller."""
__version__ = "0.1.0"

from .device import MudraLink
from .protocol import GestureType, NavigationDirection

__all__ = ["MudraLink", "GestureType", "NavigationDirection"]
```

**Step 3: Commit**

```bash
git add prodilink/device.py prodilink/__init__.py
git commit -m "feat: add MudraLink device class with full event system"
```

---

## Task 8: Create example scripts

**Files:**
- Create: `examples/basic_gestures.py`
- Create: `examples/raw_data.py`
- Create: `examples/scan_devices.py`

**Step 1: Write examples/scan_devices.py**

```python
"""Scan for Mudra Link devices and print their info."""
import asyncio
from prodilink.ble import BleConnection

async def main():
    print("Scanning for Mudra Link devices...")
    devices = await BleConnection.scan(timeout=10.0)
    if not devices:
        print("No devices found.")
        return
    for d in devices:
        print(f"  {d.name} ({d.address})")

asyncio.run(main())
```

**Step 2: Write examples/basic_gestures.py**

```python
"""Connect to Mudra Link and print gestures."""
import asyncio
from prodilink import MudraLink

async def main():
    print("Scanning...")
    device = await MudraLink.discover()
    print(f"Found: {device.name} ({device.address})")

    await device.connect()
    print(f"Connected! Battery: {device.battery_level}%")
    print(f"Firmware: {device.firmware_version}")
    print("Listening for gestures (Ctrl+C to stop)...")

    @device.on_gesture
    def on_gesture(gesture):
        print(f"Gesture: {gesture.name}")

    @device.on_pressure
    def on_pressure(value):
        print(f"Pressure: {value:.2f}")

    @device.on_button
    def on_button(state):
        print(f"Button: {state}")

    try:
        await device.stream()
    except KeyboardInterrupt:
        await device.disconnect()
        print("Disconnected.")

asyncio.run(main())
```

**Step 3: Write examples/raw_data.py**

```python
"""Stream raw SNC and IMU data from Mudra Link."""
import asyncio
from prodilink import MudraLink

async def main():
    device = await MudraLink.discover()
    await device.connect()
    print(f"Connected to {device.name}")

    await device.enable_snc()
    await device.enable_imu_acc()
    await device.enable_imu_gyro()

    @device.on_raw_snc
    def on_snc(data):
        print(f"SNC [{len(data)} bytes]: {data[:20].hex()}...")

    @device.on_raw_imu
    def on_imu(data):
        print(f"IMU [{len(data)} bytes]: {data[:20].hex()}...")

    try:
        await device.stream()
    except KeyboardInterrupt:
        await device.disconnect()

asyncio.run(main())
```

**Step 4: Commit**

```bash
git add examples/
git commit -m "feat: add example scripts for scanning, gestures, and raw data"
```

---

## Task 9: Create BLE GATT scanner tool (for when device arrives)

**Files:**
- Create: `tools/ble_scanner.py`

**Step 1: Write tools/ble_scanner.py**

```python
"""Enumerate all GATT services and characteristics on a Mudra Link device.

Run this when the device arrives to validate our protocol knowledge
and discover any undocumented services/characteristics.
"""
import asyncio
from bleak import BleakScanner, BleakClient
from prodilink.protocol import Service, Characteristic

KNOWN_SERVICES = {v for k, v in vars(Service).items() if not k.startswith("_")}
KNOWN_CHARS = {v for k, v in vars(Characteristic).items() if not k.startswith("_")}

async def main():
    print("Scanning for Mudra devices...")
    devices = []
    def callback(device, _):
        if device.name and "Mudra" in device.name:
            devices.append(device)
    scanner = BleakScanner(detection_callback=callback)
    await scanner.start()
    await asyncio.sleep(10)
    await scanner.stop()

    if not devices:
        print("No Mudra devices found.")
        return

    device = devices[0]
    print(f"\nConnecting to {device.name} ({device.address})...")

    async with BleakClient(device) as client:
        print(f"Connected. Enumerating services...\n")

        for service in client.services:
            known = "KNOWN" if service.uuid in KNOWN_SERVICES else "UNKNOWN"
            print(f"[{known}] Service: {service.uuid}")
            print(f"  Description: {service.description}")

            for char in service.characteristics:
                known_c = "KNOWN" if char.uuid in KNOWN_CHARS else "UNKNOWN"
                print(f"  [{known_c}] Characteristic: {char.uuid}")
                print(f"    Properties: {char.properties}")
                print(f"    Description: {char.description}")

                # Try to read readable characteristics
                if "read" in char.properties:
                    try:
                        value = await client.read_gatt_char(char.uuid)
                        print(f"    Value: {value.hex()} ({value})")
                    except Exception as e:
                        print(f"    Read error: {e}")

                for desc in char.descriptors:
                    print(f"    Descriptor: {desc.uuid} = {desc.description}")

asyncio.run(main())
```

**Step 2: Commit**

```bash
git add tools/ble_scanner.py
git commit -m "feat: add BLE GATT enumeration tool for device validation"
```

---

## Task 10: Copy and annotate the decompiled SDK for reference

**Files:**
- Create: `re/python_sdk/` directory with annotated copies of key source files
- Create: `re/protocol/gatt_services.md`
- Create: `re/protocol/packet_formats.md`

**Step 1: Copy and annotate key SDK files**

Copy the most important files from the installed SDK to `re/python_sdk/` with inline annotations explaining what each section does for the protocol.

**Step 2: Write re/protocol/gatt_services.md**

Full documentation of all discovered services and characteristics with their UUIDs, directions, and data formats.

**Step 3: Write re/protocol/packet_formats.md**

Full documentation of all packet formats: command notifications, firmware status, navigation deltas, gesture events, pressure, battery, charging, serial number.

**Step 4: Commit**

```bash
git add re/
git commit -m "docs: add annotated SDK analysis and protocol documentation"
```

---

## Execution Order

Tasks 1-2 can run in parallel (project setup + Android SDK decompilation).
Tasks 3-5 depend on Task 1 (need project structure).
Task 6 depends on Task 2 (needs command bytes).
Task 7 depends on Tasks 3-6.
Tasks 8-10 depend on Task 7.

**Critical path:** Task 2 (extracting firmware command bytes from Android SDK) is the only blocker for a fully functional library. Everything else is already known from the Python SDK analysis.

**When the device arrives:**
1. Run `tools/ble_scanner.py` to validate all UUIDs
2. Run `examples/basic_gestures.py` to test gesture detection
3. Run `examples/raw_data.py` to capture raw SNC/IMU bytes for format analysis
4. If any commands don't work, capture BLE traffic to debug
