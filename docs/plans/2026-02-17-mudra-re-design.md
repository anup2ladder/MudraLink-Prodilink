# Prodilink: Open-Source Mudra Link Controller

**Date:** 2026-02-17
**Status:** Approved

## Goal

Reverse-engineer the Mudra Link BLE protocol by decompiling the official Python and Android SDKs. Build an independent Python library ("Prodilink") that communicates with the Mudra Link directly over BLE -- no license server, no proprietary software, full control over all device features.

## Device Overview

- **Device:** Mudra Link by Wearable Devices Ltd.
- **Sensors:** 3x SNC (surface nerve conductance/sEMG), 6-DoF IMU (accel + gyro)
- **Communication:** BLE only (USB-C is charging only), minimum BLE 4.2
- **On-device AI:** Neural network gesture classification runs on embedded processor
- **HID mode:** Standard BLE HID (UUID `0x1812`) for keyboard/mouse emulation
- **FCC ID:** 2A5CU-MUDRABAND

## Approach: SDK Autopsy (Approach A)

Decompile both official SDKs to extract the BLE protocol, then build our own library.

### Phase 1: Python SDK Decompilation

1. Install `mudra-sdk` (pip) into isolated venv
2. Extract all `.py` source files from the installed package
3. Identify and document:
   - BLE service UUIDs (custom 128-bit)
   - Characteristic UUIDs for each data stream
   - Packet formats (byte layout, data types, endianness)
   - Connection handshake sequence
   - License validation mechanism (to understand and bypass)
4. If native extensions (`.so`, `.dll`, `.pyd`) exist, analyze with `strings`, `objdump`, `nm`, or Ghidra

### Phase 2: Android SDK Decompilation

1. Download `.aar` from github.com/wearable-devices/AndroidSDK
2. Decompile with `jadx` to readable Java source
3. Cross-reference all findings with Python SDK analysis
4. Document any additional protocol details

### Phase 3: Protocol Documentation

For each BLE characteristic discovered:
- UUID
- Direction (read / write / notify)
- Payload format (byte offsets, data types, endianness)
- Purpose and data semantics
- Sample data

Output: `re/protocol/` directory with complete protocol specification.

## Project Structure

```
Prodilink/
├── docs/plans/                  # Design documents
├── re/                          # Reverse engineering workspace
│   ├── python_sdk/              # Decompiled/annotated Python SDK
│   ├── android_sdk/             # Decompiled Android .aar (jadx)
│   ├── protocol/                # Discovered BLE protocol docs
│   │   ├── gatt_services.md
│   │   ├── packet_formats.md
│   │   └── state_machine.md
│   └── notes/                   # RE session notes
├── prodilink/                   # The open-source library
│   ├── __init__.py
│   ├── ble.py                   # BLE connection (bleak)
│   ├── protocol.py              # Packet parsing/construction
│   ├── device.py                # MudraLink device class
│   ├── gestures.py              # Gesture types and events
│   ├── sensors.py               # Raw SNC + IMU data
│   └── hid.py                   # HID/firmware target config
├── tools/                       # RE helper scripts
│   ├── decompile_python_sdk.py
│   ├── decompile_android_sdk.py
│   └── ble_scanner.py
├── examples/
├── tests/
├── pyproject.toml
└── CLAUDE.md
```

## Library Design

**Built on:** `bleak` (cross-platform BLE for Python)
**Style:** Async-first, decorator-based callbacks
**Target platform:** Linux (Manjaro)

### Core Modules

- **`ble.py`** -- BLE connection management, service discovery, characteristic subscriptions, reconnection
- **`protocol.py`** -- Binary packet parser/builder for all characteristics
- **`device.py`** -- High-level `MudraLink` class: scan, connect, configure, stream
- **`gestures.py`** -- Gesture event types (Tap, DoubleTap, Twist, DoubleTwist, press/release, navigation)
- **`sensors.py`** -- Raw data streams: SNC (3ch x 18), IMU accel/gyro (3ch x 8)
- **`hid.py`** -- Firmware target configuration (routing data to HID vs app)

### Target API

```python
from prodilink import MudraLink

async def main():
    device = await MudraLink.discover()
    await device.connect()

    @device.on_gesture
    def handle_gesture(gesture):
        print(f"Gesture: {gesture}")

    @device.on_pressure
    def handle_pressure(value):
        print(f"Pressure: {value}")

    @device.on_raw_snc
    def handle_snc(channels, rms):
        print(f"SNC: {channels.shape}")  # (3, 18)

    await device.stream()
```

## Key Constraints

- **Linux only** for initial development
- **No proprietary dependencies** -- must work without any Mudra software installed
- **No license server communication** -- the library must not phone home
- **Python 3.10+** with async/await
- **bleak** as the only BLE dependency

## RE Attack Surfaces

1. **Python SDK source** (`pip install mudra-sdk`) -- Python code wrapping bleak
2. **Android SDK** (`.aar` decompiled via jadx) -- Java BLE implementation
3. **tensorflowMudra repo** (Apache-2.0) -- gesture classification model architecture
4. **mudrastudio-sample** -- HTML apps that may use WebBluetooth with visible UUIDs
5. **FCC filing 2A5CU-MUDRABAND** -- internal photos for chip identification
6. **nRF Connect scan** -- GATT service enumeration when device arrives

## Known BLE Details

- HID mode: standard HID over GATT (`0x1812`)
- Likely standard services: Battery (`0x180F`), Device Info (`0x180A`)
- Custom GATT services for: gestures, SNC, IMU, pressure, navigation, firmware config
- SDK uses bleak's GATT read/write/notify operations

## Data Streams (from SDK API)

| Stream | Format | License (proprietary) |
|--------|--------|-----------------------|
| Gesture events | enum (Tap, DoubleTap, Twist, DoubleTwist) | Main |
| Button state | Press/Release | Main |
| Pressure | float 0.0-1.0 | Main |
| Navigation | delta_x, delta_y (int) | Main |
| Navigation direction | 12-direction enum | Main |
| SNC raw | 54 floats (3ch x 18) + 3 RMS | RawData |
| IMU gyro | 24 floats (3ch x 8) | RawData |
| IMU accelerometer | 24 floats (3ch x 8) | RawData |
| Battery level | int 0-100 | None |
| Charging status | bool | None |
