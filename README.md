# Prodilink

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Version](https://img.shields.io/badge/version-0.3.0-orange)

Open-source Python library for the [Mudra Link](https://www.wearabledevices.co.il/) wristband. Full device control over BLE, no proprietary software required.

## Features

- 20 gesture types with directional pinch detection (left, right, up, down, roll)
- Analog pressure sensing (0.0 to 1.0)
- 6-axis IMU: accelerometer and gyroscope
- Navigation delta tracking (air mouse)
- Detailed battery information: voltage, cycles, capacity, health
- HID mapper: bind gestures to keyboard shortcuts, saved on-device
- Secondary device management
- WebSocket server and web dashboard
- Full async Python API with context manager support
- Auto-reconnect with configurable retry
- 383+ unit tests

## Requirements

- Python 3.10+
- Linux with BlueZ (tested on Manjaro)
- Mudra Link wristband (paired via `bluetoothctl`)

## Installation

```bash
pip install prodilink
```

For development:

```bash
git clone https://github.com/jaytheprodigy16/prodilink && pip install -e ".[dev]"
```

## Quick Start

**Basic gesture streaming:**

```python
import asyncio
from prodilink import MudraLink

async def main():
    async with await MudraLink.discover() as device:
        await device.enable_gestures()

        @device.on_gesture
        def handle(gesture):
            print(f"Gesture: {gesture.name}")

        await device.stream()

asyncio.run(main())
```

**Battery info:**

```python
async with await MudraLink.discover() as device:
    await device.request_battery_info()
    await asyncio.sleep(1.0)
    if device.battery_info:
        print(f"Voltage: {device.battery_info.voltage:.2f}V")
        print(f"Cycles: {device.battery_info.cycles:.1f}")
```

**Pressure and navigation:**

```python
@device.on_pressure
def on_pressure(value):
    print(f"Pressure: {value:.0%}")

@device.on_nav_delta
def on_nav(dx, dy):
    print(f"Navigation: ({dx}, {dy})")
```

## CLI Usage

```bash
prodilink scan                    # Find devices
prodilink info                    # Device info
prodilink gestures                # Stream gestures
prodilink gestures --directional  # With directional pinch
prodilink serve                   # Start web dashboard
prodilink rebind status           # Show HID config
prodilink rebind enable           # Enable gesture-to-HID
```

## HID Mapper

The Mudra Link has a built-in BLE HID profile. When enabled, gestures trigger keystrokes directly from the band firmware with no host software needed. The band acts as a standalone BLE HID keyboard for any paired device: phone, tablet, or PC.

Bindings are saved on-device and persist across reboots. Configure them with `prodilink rebind` or through the web dashboard.

```bash
prodilink rebind status           # Show current bindings
prodilink rebind enable           # Enable gesture-to-HID
prodilink rebind mode keyboard    # Switch to keyboard mode
prodilink rebind dump             # Dump raw mapper data
prodilink rebind reset            # Reset to factory defaults
```

## Web Dashboard

```bash
prodilink serve                   # Start at http://localhost:8765
prodilink serve --host 0.0.0.0   # Allow network access
prodilink serve --port 9000      # Custom port
```

Open `http://localhost:8765` in your browser. The dashboard has five tabs:

- **Dashboard** -- live event feed, battery status, feature overview
- **Device Control** -- toggle sensors, configure hand/mode/speed settings
- **Live Sensors** -- real-time pressure gauge, IMU line charts, navigation delta plot
- **Gesture Mapping** -- visual editor to bind gestures to keyboard/mouse actions
- **HID Mapper** -- read, write, and reset the band's built-in HID mapper data

Multiple browser tabs can connect simultaneously. The web UI communicates through a WebSocket server that bridges to the BLE connection.

## API Reference

### MudraLink methods

| Method | Description |
|--------|-------------|
| `MudraLink.discover()` | Scan for and return the first Mudra Link found |
| `MudraLink.discover_all()` | Return all nearby Mudra Link devices |
| `MudraLink.from_address(addr)` | Connect by known BLE address |
| `device.connect()` | Connect to the device |
| `async with await MudraLink.discover() as device` | Connect with context manager (auto-disconnects) |
| `device.disconnect()` | Disconnect |
| `device.stream()` | Block and process events until disconnected |
| `device.enable_gestures()` | Enable gesture detection |
| `device.enable_pressure()` | Enable pressure sensing |
| `device.enable_navigation()` | Enable navigation/air mouse |
| `device.enable_snc()` | Enable SNC (sEMG) stream |
| `device.enable_imu_acc()` | Enable accelerometer stream |
| `device.enable_imu_gyro()` | Enable gyroscope stream |
| `device.enable_directional_pinch()` | Enable IMU-based directional pinch classification |
| `device.request_battery_info()` | Request detailed battery metrics |
| `device.refresh_status()` | Re-read device status |
| `device.set_hand(hand)` | Set hand type: `"left"` or `"right"` |
| `device.set_band_mode(mode)` | Set band mode: `"mudra_band"` or `"mudra_link"` |
| `device.set_air_mouse_speed(x, y)` | Set air mouse pointer speed (0-255) |
| `device.get_hid_mapper(mode)` | Read current HID mapper payload from device |
| `device.set_hid_mapping(data)` | Write HID key bindings to device |
| `device.set_mapper_mode(mode)` | Switch mapper mode: `"mouse"` or `"keyboard"` |
| `device.enable_gesture_to_hid()` | Route gestures to HID output |
| `device.enable_nav_to_hid()` | Route navigation to HID mouse output |
| `device.get_secondary_devices()` | List paired secondary devices |
| `device.pair_secondary_device(type)` | Pair a secondary device |

### Callbacks

Register callbacks as decorators:

```python
@device.on_gesture          # GestureType
@device.on_pressure         # float (0.0-1.0)
@device.on_button           # "press" | "release"
@device.on_nav_delta        # (dx: int, dy: int)
@device.on_nav_direction    # NavigationDirection
@device.on_imu              # IMUSample
@device.on_battery_changed  # int (0-100)
@device.on_charging_changed # bool
@device.on_battery_info     # BatteryInformation
@device.on_mapper_data      # bytes (122-byte HID mapper blob)
@device.on_raw_snc          # bytes
@device.on_raw_imu          # bytes
@device.on_raw_command      # bytes (raw COMMAND notification)
@device.on_feature_state    # (group: int, sub: int, enabled: bool)
@device.on_air_mouse_calibration  # no args
@device.on_secondary_device # (event_type: str, payload)
@device.on_disconnect       # no args
```

### Directional pinch

The Mudra firmware sends all directional pinches as `LEFT_PINCH`. Prodilink reclassifies them using IMU data:

```python
from prodilink import ClassifierConfig

config = ClassifierConfig(
    window_ms=300,           # IMU sample window before pinch event
    lateral_threshold=1500,  # accel X for left/right
    vertical_threshold=1500, # accel Y for up/down
    roll_threshold=2000,     # gyro Z for roll
)
await device.enable_directional_pinch(config)
```

`LEFT_PINCH` events become one of: `LEFT_PINCH`, `RIGHT_PINCH`, `UP_PINCH`, `DOWN_PINCH`, `PINCH_ROLL_LEFT`, `PINCH_ROLL_RIGHT`.

## Architecture

```
prodilink/
  protocol.py   - BLE UUIDs, enums, packet parsers
  commands.py   - Firmware command builder
  ble.py        - BLE connection management (auto-reconnect)
  device.py     - High-level MudraLink API
  classifier.py - IMU directional pinch classifier
  recorder.py   - Data recording and export
  server.py     - WebSocket server bridge
  cli.py        - Command-line interface
  web/
    index.html  - Self-contained web dashboard (no build step)
```

## Reverse Engineering

Prodilink was built by reverse-engineering the official Mudra SDKs (Android and Python). The Android SDK's native library (`libMudraAndroid.so`, ARM64) was disassembled to extract all 53 firmware command byte arrays. The Java SDK layer was decompiled for notification parsing and connection flow. The Python SDK (`mudra-sdk 0.2.0`) was used for protocol validation.

Key finding: the license system exists only in the SDK software. The device firmware accepts all commands regardless of licensing. Prodilink bypasses the SDK entirely and talks to the device directly over BLE.

See [`re/protocol/PROTOCOL_REFERENCE.md`](re/protocol/PROTOCOL_REFERENCE.md) for the complete protocol specification.

## Contributing

Run the test suite:

```bash
pytest tests/ -v
```

Code style matches the existing patterns in the codebase. All BLE operations are async. Keep new modules consistent with the existing architecture.

## License

MIT
