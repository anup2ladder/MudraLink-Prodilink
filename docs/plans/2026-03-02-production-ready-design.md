# Prodilink Production-Ready Design

**Date:** 2026-03-02
**Goal:** Make Prodilink production-ready as the open-source API for Mudra Link wristbands — both a pip-installable library and a standalone tool with CLI/web UI.

---

## Section 1: BLE Connection Sequence (SDK-Aligned)

### Problem

Our current connection flow is:
1. Connect BleakClient
2. Immediately subscribe to all notifications
3. Read device info
4. Done

The official Python SDK's flow is:
1. Connect BleakClient
2. **Sleep 10 seconds** for device initialization
3. Discover services and enumerate characteristics
4. Subscribe to notifications only on characteristics that support notify/indicate
5. Read battery, firmware version, serial number, charging state
6. Request general status and air mouse status
7. Set hand type and model type

**Impact:** Connecting without initialization time causes the device to send data before we're ready, leading to missed/garbled notifications. The 10s sleep is excessive but some stabilization time is necessary.

### Design

Update `BleConnection.connect()` and `MudraLink.connect()` to follow the SDK's connection sequence:

1. Connect BleakClient
2. Sleep 2 seconds (adaptive — not 10s, but enough for device init)
3. Subscribe to notifications with proper error handling per-characteristic
4. Read device info (battery, firmware, serial, charging)
5. Request general status + air mouse status
6. Small delay for status responses to arrive

The 2s delay is a reasonable starting point based on BLE connection interval timing. If device testing shows it needs more, we can increase.

### Changes
- `ble.py`: Add configurable `post_connect_delay` parameter (default 2.0s)
- `device.py`: `connect()` calls `refresh_status()` and waits for responses as part of init

---

## Section 2: Bug Fixes

### 2a. set_scroll_direction writes wrong byte index

**Bug:** `CommandBuilder.set_scroll_direction()` writes to `cmd[1]` instead of `cmd[2]`.

Template is `[0x58, 0x01, 0x00]` where `0x01` at index 1 is the discriminator between scroll_speed and scroll_direction. Writing the direction value to `cmd[1]` overwrites this discriminator.

**Fix:** Change `cmd[1] = direction & 0xFF` to `cmd[2] = direction & 0xFF`.

### 2b. Feature re-enable logic in server.py

**Bug:** When any feature state shows disabled, server blindly re-enables gestures + pressure + navigation after 500ms. This causes:
- Features the user intentionally disabled get re-enabled
- Potential command storms if multiple features toggle

**Fix:** Remove the automatic re-enable logic entirely. The web UI should explicitly control which features are enabled. If the device toggles features off (e.g., button press), the user can re-enable via UI.

### 2c. Silent exception swallowing in device info reads

**Bug:** `device.py:161-162` catches all exceptions with `pass`. If BLE reads fail during init, there's no indication why device info is empty.

**Fix:** Log at debug level instead of swallowing silently.

### 2d. Update PROTOCOL_REFERENCE.md

The gesture type table (section 5.4) and navigation direction table (section 5.5) have incorrect values from the Android SDK. Update to match the official Python SDK's `GestureType` and `NavigationDirectionGesture` enums which are the correct values.

---

## Section 3: Missing Commands & Protocol Gaps

### 3a. Add pinch pressure enable/disable

The Python SDK has `enablePinchPressure` (opcode 53) and `disablePinchPressure` (opcode 54). These are missing from our command table.

Based on the pattern of other enable/disable commands in the SNC/pressure family (0x06 prefix):
- Enable SNC: `[0x06, 0x00, 0x01]`
- Disable SNC: `[0x06, 0x00, 0x00]`
- Enable Pressure: `[0x06, 0x01, 0x01]`
- Disable Pressure: `[0x06, 0x01, 0x00]`

Pinch pressure is likely `[0x06, 0x02, 0x01]` / `[0x06, 0x02, 0x00]` (next sub-type in the 0x06 family). However, since we can't verify without the native binary or device, we should add the command enum entries with a TODO noting the bytes need device verification.

**Alternative:** Extract the bytes from the Python SDK's native library if available on the system. The `ComputationWrapper.get_firmware_command_bytes(53)` call would return the actual bytes.

### 3b. Add missing device API methods

From the SDK's capabilities that we should expose:
- `enable_pinch_pressure()` / `disable_pinch_pressure()` (once bytes are verified)
- `recenter_imu()` (already in CommandBuilder, not in MudraLink)
- `reset_air_mouse()` (already in CommandBuilder, not in MudraLink)

---

## Section 4: Server & Web UI Hardening

### 4a. Server command handler robustness

Current issues:
- No rate limiting on commands
- No validation of value types/ranges for `set` commands
- Broadcast can accumulate dead clients between broadcasts

**Fix:**
- Add type validation for set command values (e.g., scroll_speed must be int 0-255)
- Validate feature names against FEATURE_MAP before dispatch
- Clean up dead clients on disconnect, not just on broadcast failure

### 4b. Server integration tests

Currently 8 tests covering ~15% of server code. Need tests for:
- scan/connect/disconnect command flow
- enable/disable feature commands
- set configuration commands
- get HID mapper
- gesture binding CRUD
- error conditions (not connected, invalid commands)
- device callback → broadcast wiring

### 4c. Web UI reliability

The web UI is a single HTML file. Key issues to address:
- Connection state can get out of sync with server
- No reconnection logic if WebSocket drops
- Feature toggles don't reflect actual device state
- IMU/sensor visualizations may overwhelm the WebSocket with data

**Fix:**
- Add WebSocket auto-reconnect with backoff
- Sync feature state from device status on connect
- Add throttling controls for high-frequency data (IMU, SNC)
- Show connection errors clearly in UI

---

## Section 5: CLI Cleanup

### Problem

`mapper` and `rebind` commands delegate to external scripts in `tools/`, requiring `sys.path` manipulation and importing from outside the package. This breaks when installed via pip.

### Design

Inline the essential functionality from `tools/rebind_band.py` into the prodilink package. The `rebind` subcommand should work entirely within the installed package.

For `mapper`: since `gesture_mapper.py` is deprecated in favor of `prodilink serve`, remove the `mapper` CLI command and direct users to `prodilink serve` instead.

### Changes
- `cli.py`: Remove `mapper` command, inline `rebind` tool functionality
- Move essential rebind logic into `prodilink/` package
- Remove `sys.path` manipulation

---

## Section 6: Packaging & Distribution

### pyproject.toml updates
- Bump version to `0.2.0` (significant changes from 0.1.0)
- Add proper `authors`, `urls` fields
- Add `[project.urls]` with GitHub link
- Consider adding `airmouse` optional dependency group for evdev

### Package structure verification
- Ensure `prodilink/web/index.html` is included in package data
- Ensure `prodilink/gesture_config.json` default is included
- Verify `prodilink` CLI entry point works after pip install

---

## Section 7: Testing Strategy

### Unit tests (expand existing)
- Server command handlers (currently ~15% → target ~80%)
- New command builders (pinch pressure)
- Connection sequence (mocked BLE)
- CLI argument parsing

### Integration test harness (for device testing later)
- Create `tests/integration/` with tests that require a real device
- Mark with `@pytest.mark.device` so they're skipped by default
- Cover: connect, enable features, receive gestures, disconnect
- Run with: `pytest tests/integration/ -v` when device is available

---

## Files Modified

| File | Changes |
|---|---|
| `prodilink/ble.py` | Post-connect delay, connection sequence alignment |
| `prodilink/device.py` | Init sequence, expose recenter/reset, debug logging |
| `prodilink/commands.py` | Fix scroll_direction, add pinch pressure commands |
| `prodilink/protocol.py` | No changes needed (enums are correct) |
| `prodilink/server.py` | Remove re-enable logic, add validation, robustness |
| `prodilink/cli.py` | Remove mapper cmd, inline rebind, clean up |
| `prodilink/web/index.html` | Auto-reconnect, state sync, throttling |
| `re/protocol/PROTOCOL_REFERENCE.md` | Fix gesture/navigation tables |
| `pyproject.toml` | Version bump, metadata |
| `tests/test_server.py` | Comprehensive server tests |
| `tests/test_commands.py` | Scroll direction fix test, pinch pressure tests |
| `tests/integration/` | **NEW** — device integration test harness |
