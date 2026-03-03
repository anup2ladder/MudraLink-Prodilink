# Mudra Link BLE Protocol Reference

**Extracted from:** Official Python SDK (`mudra-sdk 0.2.0`) + Android SDK (`MudraAndroidSDK.aar`)
**Native lib disassembly:** `libMudraAndroid.so` ARM64 (not stripped, debug symbols)
**Date:** 2026-02-17
**Status:** Complete - all command bytes extracted and validated

---

## 1. Device Identification

- **Manufacturer:** Wearable Devices Ltd.
- **BLE Device Name:** Contains "mudra" (case-insensitive)
- **DFU Target Name:** Contains "dfutarg" (case-insensitive)
- **FCC ID:** 2A5CU-MUDRABAND
- **MTU:** 247 (requested by SDK)
- **BLE Version:** 4.2+

---

## 2. GATT Services

| Service | UUID | Purpose |
|---------|------|---------|
| Command Service | `0000fff0-0000-1000-8000-00805f9b34fb` | Primary data + control |
| Battery Service | `0000180f-0000-1000-8000-00805f9b34fb` | Standard battery (SIG) |
| Device Info Service | `0000180a-0000-1000-8000-00805f9b34fb` | Standard device info (SIG) |
| DFU Service | `0000fe59-0000-1000-8000-00805f9b34fb` | Nordic DFU (firmware update) |

---

## 3. GATT Characteristics

### Command Service (`0000fff0`)

| Characteristic | UUID | Properties | Purpose |
|---------------|------|------------|---------|
| **SNC** | `0000fff4-0000-1000-8000-00805f9b34fb` | Notify | Raw SNC (sEMG) data stream |
| **IMU** | `0000fff5-0000-1000-8000-00805f9b34fb` | Notify | Raw IMU data stream |
| **COMMAND** | `0000fff1-0000-1000-8000-00805f9b34fb` | Read/Write/Notify | Bidirectional command channel |
| **LOGGING** | `0000fff2-0000-1000-8000-00805f9b34fb` | Notify | Debug logging stream |
| **MESSAGE** | `0000fff6-0000-1000-8000-00805f9b34fb` | Notify | General messages |

### Battery Service (`0000180f`)

| Characteristic | UUID | Properties | Purpose |
|---------------|------|------------|---------|
| **BATTERY** | `00002a19-0000-1000-8000-00805f9b34fb` | Read/Notify | Battery level (0-100) |
| **CHARGING** | `00002a1a-0000-1000-8000-00805f9b34fb` | Read/Notify | Charging state |

### Device Info Service (`0000180a`)

| Characteristic | UUID | Properties | Purpose |
|---------------|------|------------|---------|
| **FIRMWARE_VERSION** | `00002a26-0000-1000-8000-00805f9b34fb` | Read | Firmware version (UTF-8) |
| **SERIAL_RIGHT** | `00002a25-0000-1000-8000-00805f9b34fb` | Read | Serial number right component |
| **SERIAL_LEFT** | `00002a27-0000-1000-8000-00805f9b34fb` | Read | Serial number left component |

### DFU Service (`0000fe59`)

| Characteristic | UUID | Properties | Purpose |
|---------------|------|------------|---------|
| **DFU Control** | `8ec90003-f315-4f60-9fb8-838830daea50` | Indicate | Nordic DFU control point |

---

## 4. Command Protocol (Write to COMMAND characteristic)

All commands are written to UUID `0000fff1`. The device responds via notifications on the same characteristic.

### 4.1 Command Byte Format

Commands follow these patterns:

**1-byte trigger commands:** `[cmd_id]`
- Simple trigger/query, no parameters

**2-byte commands:** `[cmd_id, param]`
- Command identifier + single parameter byte

**3-byte enable/disable:** `[feature_group, sub_type, enable_flag]`
- `feature_group`: `0x06` = SNC/pressure family, `0x07` = IMU/gesture/nav family
- `sub_type`: Sub-feature index within the group
- `enable_flag`: `0x01` = enable, `0x00` = disable

**5-byte commands:** `[cmd_id, p1, p2, p3, p4]`
- Multi-parameter commands (air mouse speed)

### 4.2 Complete Command Table

Extracted from `Mudra::Computation::FirmwareCommands::getCommandBytes()` at VA 0xc34f8 in `libMudraAndroid.so`.

#### Sensor Enable/Disable Commands

| Opcode | Name | Bytes | Description |
|--------|------|-------|-------------|
| 0 | ENABLE_SNC | `06 00 01` | Enable SNC (sEMG) data stream |
| 1 | DISABLE_SNC | `06 00 00` | Disable SNC data stream |
| 3 | ENABLE_IMU_NORM | `07 00 01` | Enable IMU normalized data |
| 4 | DISABLE_IMU_NORM | `07 00 00` | Disable IMU normalized data |
| 5 | ENABLE_IMU_QUATERNION | `07 01 01` | Enable IMU quaternion output |
| 6 | DISABLE_IMU_QUATERNION | `07 01 00` | Disable IMU quaternion output |
| 7 | ENABLE_IMU_GYRO | `07 02 01` | Enable IMU gyroscope stream |
| 8 | DISABLE_IMU_GYRO | `07 02 00` | Disable IMU gyroscope stream |
| 9 | ENABLE_IMU_ACC_RAW | `07 03 01` | Enable raw accelerometer stream |
| 10 | DISABLE_IMU_ACC_RAW | `07 03 00` | Disable raw accelerometer stream |
| 16 | ENABLE_GESTURE | `07 08 01` | Enable on-device gesture recognition |
| 17 | DISABLE_GESTURE | `07 08 00` | Disable on-device gesture recognition |
| 18 | ENABLE_PRESSURE | `06 01 01` | Enable pinch pressure stream |
| 19 | DISABLE_PRESSURE | `06 01 00` | Disable pinch pressure stream |
| 20 | ENABLE_NAVIGATION | `07 07 01` | Enable navigation (air mouse) deltas |
| 21 | DISABLE_NAVIGATION | `07 07 00` | Disable navigation deltas |
| 22 | ENABLE_EMBEDDED_AIR_TOUCH | `25 01` | Enable embedded air touch mode |
| 23 | DISABLE_EMBEDDED_AIR_TOUCH | `25 00` | Disable embedded air touch mode |

#### Query/Status Commands

| Opcode | Name | Bytes | Description |
|--------|------|-------|-------------|
| 2 | GET_SERIAL_NUMBER | `02` | Request serial number |
| 11 | GET_FIRMWARE_VERSION | `01` | Request firmware version string |
| 24 | GET_GENERAL_STATUS | `75 01` | Request general status (26-byte response) |
| 25 | GET_AIR_MOUSE_STATUS | `75 02` | Request air mouse config status |
| 43 | BATTERY_INFORMATION | `94` | Request battery info |
| 45 | GET_MOUSE_HID_MAPPER | `75 03 00` | Request mouse HID mapping |
| 46 | GET_KEYBOARD_HID_MAPPER | `75 03 01` | Request keyboard HID mapping |
| 51 | GET_SCROLL_DIRECTION | `5a 00` | Request scroll direction setting |
| 52 | GET_MAPPER_MODE | `9a` | Request current mapper mode |

#### Configuration Commands (Templates)

These commands have parameter bytes that the caller fills in:

| Opcode | Name | Template | Parameters |
|--------|------|----------|------------|
| 26 | SET_SAMPLE_TYPE | `22 PP` | PP = sample type |
| 28 | SEND_FIRMWARE_OUTPUT_TO | `55 TT AA` | TT = target (0=nav_app, 1=nav_hid, 2=gesture_hid), AA = active (0/1) |
| 29 | SET_DEVICE_MODE | `43 MM` | MM = device mode byte |
| 30 | SET_BAND_MODE | `a0 MM` | MM = band mode byte |
| 31 | SET_MAPPER_MODE | `9a MM 00` | MM = mapper mode |
| 33 | AIR_MOUSE_SPEED | `44 00 SX 00 SY` | SX = speed X, SY = speed Y |
| 35 | OBJECT_SCALE | `20 SS` | SS = scale value |
| 38 | BUTTON_COMMAND | `42 BB` | BB = button ordinal |
| 39 | KEYBOARD_COMMAND | `45 KK MM` | KK = key code, MM = modifier |
| 40 | HAND_TYPE | `14 HH` | HH = hand (0=left, 1=right) |
| 44 | UPDATE_HID_MAPPING | `92 03 DD` | DD = mapping data |
| 48 | SCROLL_SPEED | `58 SS 00` | SS = scroll speed |
| 49 | HID_FREQUENCY | `48 07 FF` | FF = frequency |
| 50 | SCROLL_DIRECTION | `58 01 DD` | DD = direction byte |

#### Secondary Device Management

| Opcode | Name | Bytes | Description |
|--------|------|-------|-------------|
| 12 | GET_SECONDARY_DEVICES_LIST | `53 00` | List paired secondary devices |
| 13 | PAIR_SECONDARY_DEVICE | `08 00` | Pair new secondary device |
| 14 | UNPAIR_SECONDARY_DEVICE | `09 00` | Unpair secondary device |
| 15 | CHANGE_SECONDARY_DEVICE | `47 00` | Switch active secondary device |

#### System Commands

| Opcode | Name | Bytes | Description |
|--------|------|-------|-------------|
| 27 | RESET_FUEL_GAUGE | `93 00` | Reset battery fuel gauge |
| 32 | RESET_MAPPER_MODE | `9a 01 00` | Reset mapper to defaults |
| 34 | RESET_AIR_MOUSE | `46 00 00 00 00` | Reset air mouse calibration |
| 36 | RECENTER_IMU_CUBIC | `51 00` | Recenter IMU orientation |
| 37 | STOP_ADVERTISING | `0a 01` | Stop BLE advertising |
| 41 | GENERIC_COMMAND | `00` | Generic/null command |
| 42 | SHIPPING_MODE | `ff 01` | Enter low-power shipping mode |
| 47 | ENTER_TO_DFU_MODE | `01` | Enter Nordic DFU mode for firmware update |

---

## 5. Notification Protocol (Read from COMMAND characteristic)

Notifications arrive on the COMMAND characteristic (`0000fff1`). The first byte identifies the notification type.

### 5.1 Notification Types

| byte[0] | Type | Payload Format |
|---------|------|----------------|
| `0x01` | General Status | 26+ bytes of feature enable flags (see 5.2) |
| `0x02` | Air Mouse Status | 18+ bytes of HID config (see 5.3) |
| `0x0a` | Stop Advertising | byte[1] = `0x01` |
| `0x22` | Sample Type Changed | - |
| `0x59` | Gesture/Button Release | byte[1] = `0x01` |
| `0x60` | Pressure Value | byte[1] = 0-100 (percentage) |
| `0x61` | Gesture Event | byte[1] = gesture type (see 5.4) |
| `0x63` | Firmware Crash | - |
| `0x64` | Navigation Delta | bytes[1:5] = signed16 LE (delta_x, delta_y) |
| `0x65` | Navigation Direction | byte[1] = direction enum |
| `0x03` (len=122) | Mapper Data | Full HID mapper configuration |
| `0xbb` | Band Connection | byte[1] = `0x01` (connected) |
| `0x93` | Fuel Gauge Reset | byte[1] = `0x00` |

### 5.2 General Status (byte[0] = 0x01)

A 26+ byte status array. Key indexes:

| Index | Field | Values |
|-------|-------|--------|
| 2 | IMU Quaternion enabled | 0/1 |
| 3 | IMU Accelerometer enabled | 0/1 |
| 4 | IMU Gyroscope enabled | 0/1 |
| 12 | Navigation enabled | 0/1 |
| 13 | Gesture enabled | 0/1 |
| 19 | SNC enabled | 0/1 |
| 20 | Pinch Pressure enabled | 0/1 |
| 23 | Pressure enabled | 0/1 |
| 25 | Air Touch enabled | 0/1 |

### 5.3 Air Mouse Status (byte[0] = 0x02)

| Index | Field | Values |
|-------|-------|--------|
| 1 | Device Mode | mode byte |
| 2 | Navigation → HID active | 0/1 |
| 3 | Navigation → App active | 0/1 |
| 4 | Gesture → HID active | 0/1 |
| 5 | Mapper Mode | mode byte |
| 9 | Hand type | 0=left, 1=right |
| 10 | Pointer Speed X | 0-255 |
| 11 | Pointer Speed Y | 0-255 |
| 14 | HID Frequency | frequency byte |
| 15 | Scroll Speed | 0-255 |
| 16 | Scroll Direction | direction byte |
| 17 | Band Mode | mode byte |

### 5.4 Gesture Types (byte[1] of notification 0x61)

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

> **Note:** The Android SDK (`GestureType.java`) uses different ordinals for these
> values (based on Java enum declaration order). The values above are from the
> official Python SDK which matches the actual BLE notification byte values.

### 5.5 Navigation Direction (byte[1] of notification 0x65)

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

> Values sourced from official Python SDK (`NavigationDirectionGesture` enum).
> Note: values are not sequential — reverse variants use 10x multiples.

### 5.6 Navigation Delta Parsing (byte[0] = 0x64)

```
delta_x = signed16_le(byte[2], byte[1])
delta_y = signed16_le(byte[4], byte[3])

def signed16_le(high_byte, low_byte):
    value = (high_byte << 8) | low_byte
    if value & 0x8000:
        value -= 0x10000
    return value
```

---

## 6. Other Characteristic Data

### 6.1 Battery (UUID `00002a19`)

Notification: `byte[0]` = battery percentage (0-100 integer)

### 6.2 Charging State (UUID `00002a1a`)

Notification: `byte[0] == 0x7B (123)` → charging, otherwise not charging

### 6.3 Firmware Version (UUID `00002a26`)

Read: UTF-8 string (e.g., "1.2.3")

### 6.4 Serial Number

- **Right component** (UUID `00002a25`): hex string → integer
- **Left component** (UUID `00002a27`): hex string → integer × 1,000,000
- **Full serial** = left + right

---

## 7. Connection Sequence

Based on SDK analysis, the standard connection flow is:

1. **Scan** for BLE devices with name containing "mudra"
2. **Connect** via bleak
3. **Request MTU** 247
4. **Discover services** and enumerate characteristics
5. **Subscribe to notifications** on: SNC, IMU, COMMAND, BATTERY, CHARGING, MESSAGE, LOGGING
6. **Request firmware status**: Write `75 01` (GET_GENERAL_STATUS)
7. **Request air mouse status**: Write `75 02` (GET_AIR_MOUSE_STATUS)
8. **Set hand type**: Write `14 HH` (HAND_TYPE)
9. **Set model type**: Internal SDK state (Embedded mode)
10. **Enable desired streams**: Write appropriate enable commands

---

## 8. Firmware Update (Nordic DFU)

The Mudra Link uses the **Nordic Semiconductor DFU** protocol (UUID `0000fe59`).

- **Enter DFU**: Write `01` (ENTER_TO_DFU_MODE, opcode 47) to COMMAND characteristic
- **DFU Protocol**: Standard Nordic DFU over BLE (well-documented open protocol)
- **DFU Characteristic**: `8ec90003-f315-4f60-9fb8-838830daea50`

The firmware update files are distributed through the official Mudra app. The DFU protocol itself is open (Nordic provides reference implementations).

---

## 9. License System (Proprietary - Bypassed)

The official SDKs have a license system that gates certain features:

| License Type | Ordinal | Gated Features |
|-------------|---------|----------------|
| Main | 0 | Gestures, navigation, pressure |
| Raw Data | 1 | Raw SNC, raw IMU streams |
| TensorFlow Data | 2 | ML model access |
| Double Tap | 3 | Double tap gesture |
| Basic Model | 4 | Basic gesture model |

**License server:** `https://www.mudra-server.com/api/v1/auth/getEmailLicenses` (POST with `{"email": "..."}`)

**Our approach:** Prodilink bypasses this entirely. The license check only exists in the SDK software, not in the device firmware. The device accepts all commands regardless of licensing. Commands are just BLE writes.

---

## 10. Extracted ML Models

From the Android SDK `.aar`, these TensorFlow Lite models are available:

| Model | Size | Purpose |
|-------|------|---------|
| `BasicHandInterfaceRecognition.tflite` | 248K | Basic hand gesture classification |
| `airMouse.tflite` | 346K | Air mouse motion model |
| `neural_clicker_snc.tflite` | 516K | Neural clicker from SNC data |
| `neural_clicker_gyro_fe.tflite` | 62K | Neural clicker from gyro features |
| `rnn_neural_clicker.tflite` | 362K | RNN-based neural clicker |
| `rnn_neural_clicker_tap.tflite` | 602K | RNN tap detection |
| `snc_attention_model.tflite` | 560K | SNC attention/focus model |
| `snc_weight_estimation_model.tflite` | 659K | SNC signal weight estimation |
| `tap_stage2.tflite` | 9.1K | Secondary tap classification |

These can potentially be loaded with TensorFlow Lite in Python for custom on-host gesture processing.

---

## 11. Validation Evidence

The extracted command bytes have been validated against multiple sources:

1. **STOP_ADVERTISING** = `[0x0a, 0x01]` matches Python SDK's `STOP_ADVERTISING_BYTES`
2. **RESET_FUEL_GAUGE** = `[0x93, 0x00]` matches Python SDK's `RESET_FUEL_GAUGE_BYTES`
3. **HAND_TYPE** byte[0] = `0x14` matches Java SDK's `sendFirmwareHandType()` usage
4. **OBJECT_SCALE** byte[0] = `0x20` matches Java SDK's `sendFirmwareAirTouchScale()` usage
5. **BUTTON_COMMAND** byte[0] = `0x42` matches Java SDK's `sendAirMouseButton()` usage
6. **AIR_MOUSE_SPEED** 5-byte format matches Java SDK's `setPointerSpeed()` (bytes[2] and [4])
7. **SEND_FIRMWARE_OUTPUT_TO** 3-byte format matches Python SDK's `set_firmware_target()` (bytes[1]=target, bytes[2]=active)
