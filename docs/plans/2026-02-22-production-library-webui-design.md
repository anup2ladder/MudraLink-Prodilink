# Prodilink: Production Library + Web UI Design

**Date:** 2026-02-22
**Status:** Approved
**Approach:** Parallel tracks — library stabilization and web UI development simultaneously

## Goals

1. Make `prodilink` a production-ready, pip-installable library for controlling Mudra Link over BLE
2. Build a web UI that fully replaces the proprietary Mudra Link software
3. Both are first-class deliverables shipped together

## Constraints

- Python 3.10+, async-first
- Minimal dependencies: `bleak` (BLE), `websockets` (server)
- Web UI: single self-contained HTML file, vanilla JS, no build toolchain
- Linux only (BlueZ)
- Single device at a time (v1)

---

## Track 1: Library Stabilization

### 1a. Fix Test Infrastructure
- Add `pydantic` to dev dependencies or strip langsmith pytest plugin
- Get all 7 test files (1,141 LOC) passing
- Unblocks all other quality work

### 1b. Harden the Event Pipeline
Known issue: events are spotty when connected to real hardware.

Root causes to investigate:
- Notification subscription timing in `ble.py:connect()` (7 characteristics subscribed sequentially)
- `parse_command_notification()` silently returning `None` for unknown notification types
- Callback dispatch in `device.py:_on_command_notify()` potentially swallowing exceptions

Fixes:
- Add structured logging throughout: BLE receive -> parse -> dispatch -> callback
- Log unknown notification types with hex dump instead of silent `None` return
- Wrap callback dispatch in try/except that logs errors without killing the handler
- Add `on_raw_command` callback for debugging (fires before parsing)

### 1c. BLE Connection Resilience
- Auto-reconnect with configurable retry count and backoff
- Connection health monitoring (periodic battery read as heartbeat)
- Proper cleanup on unexpected disconnect (cancel pending futures, flush callbacks)

### 1d. Protocol Audit
- Cross-reference every parser in `protocol.py` against `PROTOCOL_REFERENCE.md`
- Verify all 53 command byte sequences against `re/firmware_commands.py`
- Document gaps between protocol reference and implementation

---

## Track 2: WebSocket Server

### Architecture

```
Browser  <--WebSocket-->  server.py  <--async-->  MudraLink  <--BLE-->  Device
```

Single Python module (`prodilink/server.py`), `websockets` library only.

### Message Protocol (JSON over WebSocket)

**Client -> Server (commands):**

| Type | Fields | Description |
|------|--------|-------------|
| `connect` | — | Discover and connect to device |
| `disconnect` | — | Disconnect from device |
| `scan` | — | Scan for available devices |
| `enable` | `feature` | Enable a sensor/feature |
| `disable` | `feature` | Disable a sensor/feature |
| `set` | `key`, `value` | Set a configuration value |
| `get` | `key`, optional `mode` | Query a value (e.g., HID mapper) |
| `refresh_status` | — | Request full status refresh |
| `set_hid_mapping` | `data` (hex) | Write HID mapper data |
| `set_gesture_binding` | `gesture`, `action` | Set gesture-to-action mapping |
| `save_gesture_config` | — | Save gesture config to disk |
| `load_gesture_config` | — | Load gesture config from disk |

**Server -> Client (events):**

| Type | Fields | Description |
|------|--------|-------------|
| `device_found` | `name`, `address` | Device discovered during scan |
| `connected` | `info` object | Device connected with full info |
| `disconnected` | — | Device disconnected |
| `gesture` | `value` | Gesture event name |
| `pressure` | `value` (0.0-1.0) | Pressure reading |
| `button` | `value` | "press" or "release" |
| `nav_delta` | `dx`, `dy` | Navigation delta |
| `nav_direction` | `value` | Navigation direction name |
| `imu` | `ax`, `ay`, `az`, `gx`, `gy`, `gz` | Parsed IMU sample |
| `battery` | `value` (0-100) | Battery level |
| `charging` | `value` (bool) | Charging state |
| `status` | `data` object | Full device status |
| `mapper_data` | `hex` | 122-byte mapper data |
| `gesture_config` | `bindings` | Current gesture config |
| `error` | `message` | Error description |

### Key Decisions
- One device at a time; multi-device out of scope for v1
- Multiple browser clients supported (broadcast)
- Gesture mapping runs server-side (ydotool/xdotool for system-wide input)
- Static file serving built in (serves HTML on GET /)
- Graceful shutdown on Ctrl+C

### Entry Point
```
prodilink serve [--port 8765] [--host 0.0.0.0]
```

---

## Track 3: Web UI Frontend

### Technology
Single self-contained HTML file with inline CSS and JS. No external dependencies, no CDN, no npm. Dark theme.

### Page Structure

**Header Bar:**
- Prodilink logo/name
- Connection status indicator (disconnected/scanning/connected)
- Device info when connected (name, battery %, firmware version)
- Connect/Disconnect button

**Tab 1: Dashboard**
- Real-time event feed with timestamps
- Battery level with charging indicator
- Quick status overview (enabled features)
- Connection health indicator

**Tab 2: Device Control**
- Feature toggles: gestures, pressure, navigation, SNC, IMU streams, air touch
- Configuration: hand, band mode, mapper mode
- Air mouse speed (X/Y sliders)
- Scroll speed/direction
- HID frequency
- Refresh status button

**Tab 3: Live Sensors**
- Pressure gauge (real-time bar/arc)
- IMU plots (accelerometer X/Y/Z, gyroscope X/Y/Z — canvas rolling line charts)
- Navigation delta 2D plot
- Gesture event log with directional pinch results

**Tab 4: Gesture Mapping**
- Visual gesture -> action binding editor
- Action types: key press, mouse click, text type, command execute
- Key picker with common keys
- Save/load/import/export config
- Test button (trigger action manually)

**Tab 5: HID Mapper**
- Current mapper mode display
- Raw mapper data hex view
- Dump/load mapper data
- Enable/disable gesture-to-HID and nav-to-HID
- Reset to factory defaults

### Visualization
- Canvas-based rolling line charts for IMU (no charting library)
- CSS animations for pressure gauge
- Rolling buffer: last N seconds of data

---

## File Structure

```
prodilink/
  __init__.py          # Add server exports
  protocol.py          # (audit fixes)
  commands.py          # (unchanged)
  status.py            # (unchanged)
  ble.py               # Hardened: reconnect, logging, error handling
  device.py            # Hardened: callback safety, logging
  classifier.py        # (unchanged)
  cli.py               # Add 'serve' subcommand
  server.py            # NEW: WebSocket bridge
  web/
    index.html         # NEW: Rebuilt web UI
tests/
  test_server.py       # NEW: Server tests
  (existing tests)     # Fixed and passing
```

### Dependencies
```toml
dependencies = [
    "bleak >= 0.21.0",
    "websockets >= 12.0",
]
```

---

## Testing Strategy

**Library tests:** Fix existing 1,141 LOC, add notification pipeline integration tests.

**Server tests:** WebSocket message round-trip, connection lifecycle, multi-client broadcast, error handling.

**Frontend:** Manual testing against real device. WebSocket mock mode in HTML for development without a device.

---

## Integration Sequence

1. Both tracks develop independently
2. Server registers all MudraLink callbacks -> serializes to JSON -> broadcasts to WS clients
3. Browser sends JSON commands -> server calls MudraLink methods
4. Gesture mapping: server loads config, `@on_gesture` triggers ydotool/xdotool
5. Integration test full stack when tracks merge
