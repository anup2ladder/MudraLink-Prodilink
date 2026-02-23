# Prodilink

Open-source Python library for the [Mudra Link](https://www.wearabledevices.co.il/) wristband. Full device control over BLE — no proprietary software, no license keys, no subscription required.

## Features

- **Gesture recognition** — tap, double tap, twist, pinch, and more
- **Directional pinch detection** — host-side IMU classification turns generic pinches into left/right/up/down/roll
- **Full sensor access** — accelerometer, gyroscope, quaternion, SNC (sEMG), pressure
- **Navigation / air mouse** — delta and direction events
- **Device configuration** — hand type, band mode, pointer speed, scroll settings
- **Gesture mapper** — bind gestures to keyboard/mouse actions (Wayland via ydotool)
- **HID rebind tool** — configure the band's built-in HID mappings for standalone use with any device
- **Web UI** — browser-based dashboard with live sensors, gesture mapping, and HID configuration
- **CLI tool** — scan, info, gesture streaming, HID rebinding from the terminal
- **Bonded device support** — auto-detects paired devices via BlueZ D-Bus (no scanning needed)

## Requirements

- Python 3.10+
- Linux with BlueZ (tested on Manjaro)
- Mudra Link wristband (paired via `bluetoothctl`)

## Installation

```bash
pip install -e .
```

## Quick Start

```python
import asyncio
from prodilink import MudraLink

async def main():
    device = await MudraLink.discover()
    await device.connect()

    print(f"Connected: {device.name} (FW {device.firmware_version})")
    print(f"Battery: {device.battery_level}%")

    await device.enable_snc()
    await device.enable_gestures()

    @device.on_gesture
    def handle(gesture):
        print(f"Gesture: {gesture.name}")

    await device.stream()

asyncio.run(main())
```

## Directional Pinch

The Mudra firmware detects "pinch" but sends all directional pinches as `LEFT_PINCH`. Prodilink fixes this by classifying the actual direction using accelerometer and gyroscope data:

```python
import asyncio
from prodilink import MudraLink

async def main():
    device = await MudraLink.discover()
    await device.connect()

    await device.enable_snc()
    await device.enable_gestures()
    await device.enable_directional_pinch()  # enables IMU + classifier

    @device.on_gesture
    def handle(gesture):
        # LEFT_PINCH is now reclassified into:
        # LEFT_PINCH, RIGHT_PINCH, UP_PINCH, DOWN_PINCH,
        # PINCH_ROLL_LEFT, PINCH_ROLL_RIGHT
        print(f"{gesture.name}")

    await device.stream()

asyncio.run(main())
```

Custom thresholds:

```python
from prodilink import ClassifierConfig

config = ClassifierConfig(
    window_ms=300,            # IMU sample window before pinch event
    lateral_threshold=1500,   # accel X for left/right
    vertical_threshold=1500,  # accel Y for up/down
    roll_threshold=2000,      # gyro Z for roll
)
await device.enable_directional_pinch(config)
```

## Gesture Mapper

Bind gestures to keyboard/mouse actions:

```bash
# Run with defaults
python tools/gesture_mapper.py

# Custom config
python tools/gesture_mapper.py my_config.json

# Generate default config
python tools/gesture_mapper.py --generate-config > config.json
```

Requires `ydotoold` running for Wayland input simulation.

## HID Rebind (Standalone Mode)

The Mudra Link has a built-in BLE HID profile. When enabled, gestures trigger keystrokes or mouse actions directly from the band firmware — no host software needed. The band works as a standalone BLE input device for any paired device (phone, tablet, PC).

```bash
# Show current HID config
python tools/rebind_band.py status

# Enable gesture → HID (band sends keystrokes/mouse on gestures)
python tools/rebind_band.py enable

# Also enable navigation → HID (air mouse pointer)
python tools/rebind_band.py enable --nav

# Switch between mouse and keyboard mapper modes
python tools/rebind_band.py mode keyboard
python tools/rebind_band.py mode mouse

# Dump raw mapper data for analysis
python tools/rebind_band.py dump
python tools/rebind_band.py dump --mapper keyboard -o kb_mapper.bin

# Load mapper data from file
python tools/rebind_band.py load kb_mapper.bin

# Reset to factory defaults
python tools/rebind_band.py reset

# Monitor HID events in real time
python tools/rebind_band.py monitor
```

Or via the CLI:

```bash
prodilink rebind                    # show HID config
prodilink rebind enable             # enable gesture → HID
prodilink rebind mode keyboard      # switch to keyboard mode
prodilink rebind dump               # dump mapper data
```

## Web UI

A browser-based dashboard for full device control — no terminal needed.

```bash
prodilink serve                    # start on localhost:8765
prodilink serve --host 0.0.0.0    # allow network access
prodilink serve --port 9000       # custom port
```

Open `http://localhost:8765` in your browser. Features:

- **Dashboard** — live event feed, battery status, feature overview
- **Device Control** — toggle sensors, configure hand/mode/speed settings
- **Live Sensors** — real-time pressure gauge, IMU line charts, navigation delta plot
- **Gesture Mapping** — visual editor to bind gestures to keyboard/mouse actions
- **HID Mapper** — read/write/reset the band's built-in HID mapper data

The web UI communicates with the device through a WebSocket server that bridges to the BLE connection. Multiple browser tabs can connect simultaneously.

## CLI

```bash
prodilink scan                     # find nearby devices
prodilink info                     # connect and show device info
prodilink gestures                 # stream gesture events
prodilink gestures --directional   # with directional pinch
prodilink mapper                   # run gesture mapper
prodilink mapper config.json       # with custom config
prodilink rebind                   # show HID config
prodilink rebind enable            # enable gesture → HID
prodilink rebind mode keyboard     # set keyboard mapper
prodilink rebind dump              # dump mapper data
prodilink rebind reset             # reset to defaults
prodilink serve                    # start web UI server
```

## API Reference

| Class | Description |
|-------|-------------|
| `MudraLink` | High-level device interface — discover, connect, stream events |
| `GestureType` | Enum of all gesture types (TAP, DOUBLE_TAP, TWIST, LEFT_PINCH, ...) |
| `NavigationDirection` | Enum of navigation directions |
| `IMUSample` | Dataclass: `ax, ay, az, gx, gy, gz` (float) |
| `PinchDirectionClassifier` | Reclassifies LEFT_PINCH using IMU data |
| `ClassifierConfig` | Tunable thresholds for the classifier |
| `CommandBuilder` | Builds raw firmware command bytes |
| `FirmwareCommand` | Enum of all 53 firmware command opcodes |
| `FirmwareStatus` | Parses device status notifications |
| `BleConnection` | Low-level BLE connection management |
| `ProdiServer` | WebSocket server bridge for the web UI |

### MudraLink Callbacks

```python
@device.on_gesture          # GestureType
@device.on_pressure         # float (0.0-1.0)
@device.on_button           # "press" | "release"
@device.on_nav_delta        # (dx: int, dy: int)
@device.on_nav_direction    # NavigationDirection
@device.on_imu              # IMUSample
@device.on_battery_changed  # int (0-100)
@device.on_charging_changed # bool
@device.on_raw_snc          # bytes
@device.on_raw_imu          # bytes
@device.on_mapper_data      # bytes (122-byte HID mapper blob)
@device.on_raw_command      # bytes (raw COMMAND notification, before parsing)
@device.on_disconnect       # no args
```

## How It Works

Prodilink was built by reverse-engineering the official Mudra SDKs:

1. **Android SDK** (`MudraAndroidSDK.aar`) — extracted `libMudraAndroid.so` (ARM64, not stripped)
2. **Disassembled** `FirmwareCommands::getCommandBytes()` at VA `0xc34f8` to extract all 53 command byte arrays
3. **Decompiled** the Java SDK layer for notification parsing and connection flow
4. **Analyzed** the Python SDK (`mudra-sdk 0.2.0`) for protocol validation

Key finding: the license system exists only in the SDK software. The device firmware accepts all commands regardless of licensing. Prodilink bypasses the SDK entirely and talks to the device directly over BLE.

See `re/RE_METHODOLOGY.md` for the full extraction process and `re/protocol/PROTOCOL_REFERENCE.md` for the complete protocol specification.

## License

MIT
