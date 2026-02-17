"""
Mudra Link Firmware Command Byte Table
=======================================

FULLY EXTRACTED from libMudraAndroid.so (ARM64, not stripped, with debug info)
Source: MudraAndroidSDK.aar → jni/arm64-v8a/libMudraAndroid.so
Function: Mudra::Computation::FirmwareCommands::getCommandBytes()
Address: 0xc34f8 (VA), FimwareCommands.cpp (note: their typo)

Validated against:
  - Python SDK STOP_ADVERTISING_BYTES = bytes([0x0a, 0x01])  ✓
  - Python SDK RESET_FUEL_GAUGE_BYTES = bytes([0x93, 0x00])  ✓
  - Java SDK MudraDevice.java command usage patterns           ✓

Command Protocol
----------------
Commands are written to BLE characteristic 0000fff1-0000-1000-8000-00805f9b34fb
(COMMAND characteristic on service 0000fff0-0000-1000-8000-00805f9b34fb).

Command format: byte[0] = command identifier, remaining bytes = parameters.
Some commands are templates where the caller fills in parameter bytes.

Byte ordering: Little-endian (ARM64 Android).
"""

from enum import IntEnum
from typing import NamedTuple


class CommandInfo(NamedTuple):
    opcode: int
    name: str
    bytes: bytes
    description: str


class FirmwareCommand(IntEnum):
    """Firmware command opcodes (0-52 from Android SDK, 53-54 from Python SDK)."""

    ENABLE_SNC = 0
    DISABLE_SNC = 1
    GET_SERIAL_NUMBER = 2
    ENABLE_IMU_NORM = 3
    DISABLE_IMU_NORM = 4
    ENABLE_IMU_QUATERNION = 5
    DISABLE_IMU_QUATERNION = 6
    ENABLE_IMU_GYRO = 7
    DISABLE_IMU_GYRO = 8
    ENABLE_IMU_ACC_RAW = 9
    DISABLE_IMU_ACC_RAW = 10
    GET_FIRMWARE_VERSION = 11
    GET_SECONDARY_DEVICES_LIST = 12
    PAIR_SECONDARY_DEVICE = 13
    UNPAIR_SECONDARY_DEVICE = 14
    CHANGE_SECONDARY_DEVICE = 15
    ENABLE_GESTURE = 16
    DISABLE_GESTURE = 17
    ENABLE_PRESSURE = 18
    DISABLE_PRESSURE = 19
    ENABLE_NAVIGATION = 20
    DISABLE_NAVIGATION = 21
    ENABLE_EMBEDDED_AIR_TOUCH = 22
    DISABLE_EMBEDDED_AIR_TOUCH = 23
    GET_GENERAL_STATUS = 24
    GET_AIR_MOUSE_STATUS = 25
    SET_SAMPLE_TYPE = 26
    RESET_FUEL_GAUGE = 27
    SEND_FIRMWARE_OUTPUT_TO = 28
    SET_DEVICE_MODE = 29
    SET_BAND_MODE = 30
    SET_MAPPER_MODE = 31
    RESET_MAPPER_MODE = 32
    AIR_MOUSE_SPEED = 33
    RESET_AIR_MOUSE = 34
    OBJECT_SCALE = 35
    RECENTER_IMU_CUBIC = 36
    STOP_ADVERTISING = 37
    BUTTON_COMMAND = 38
    KEYBOARD_COMMAND = 39
    HAND_TYPE = 40
    GENERIC_COMMAND = 41
    SHIPPING_MODE = 42
    BATTERY_INFORMATION = 43
    UPDATE_HID_MAPPING = 44
    GET_MOUSE_HID_MAPPER = 45
    GET_KEYBOARD_HID_MAPPER = 46
    ENTER_TO_DFU_MODE = 47
    SCROLL_SPEED = 48
    HID_FREQUENCY = 49
    SCROLL_DIRECTION = 50
    GET_SCROLL_DIRECTION = 51
    GET_MAPPER_MODE = 52


# ============================================================================
# THE COMMAND BYTE TABLE
# ============================================================================
# Extracted by disassembling getCommandBytes() switch statement.
#
# Format patterns:
#   1-byte:  [cmd_id]                    — trigger/query commands
#   2-byte:  [cmd_id, param]             — commands with one parameter
#   3-byte:  [cmd_id, sub_type, enable]  — enable/disable with sub-type
#   5-byte:  [cmd_id, p1, p2, p3, p4]   — multi-parameter commands
#
# For 3-byte enable/disable pairs:
#   byte[0] = feature group (0x06=SNC/pressure, 0x07=IMU/gesture/nav)
#   byte[1] = sub-feature index
#   byte[2] = 0x01 (enable) or 0x00 (disable)
#
# For template commands (2-byte, 5-byte):
#   The second byte (and beyond) are zeroed in the template.
#   The caller fills them in before writing to BLE.
# ============================================================================

COMMAND_BYTES: dict[FirmwareCommand, bytes] = {
    # === SNC (Surface Nerve Conductance / sEMG) ===
    FirmwareCommand.ENABLE_SNC:              bytes([0x06, 0x00, 0x01]),
    FirmwareCommand.DISABLE_SNC:             bytes([0x06, 0x00, 0x00]),

    # === IMU Streams ===
    FirmwareCommand.ENABLE_IMU_NORM:         bytes([0x07, 0x00, 0x01]),
    FirmwareCommand.DISABLE_IMU_NORM:        bytes([0x07, 0x00, 0x00]),
    FirmwareCommand.ENABLE_IMU_QUATERNION:   bytes([0x07, 0x01, 0x01]),
    FirmwareCommand.DISABLE_IMU_QUATERNION:  bytes([0x07, 0x01, 0x00]),
    FirmwareCommand.ENABLE_IMU_GYRO:         bytes([0x07, 0x02, 0x01]),
    FirmwareCommand.DISABLE_IMU_GYRO:        bytes([0x07, 0x02, 0x00]),
    FirmwareCommand.ENABLE_IMU_ACC_RAW:      bytes([0x07, 0x03, 0x01]),
    FirmwareCommand.DISABLE_IMU_ACC_RAW:     bytes([0x07, 0x03, 0x00]),

    # === Gesture Recognition ===
    FirmwareCommand.ENABLE_GESTURE:          bytes([0x07, 0x08, 0x01]),
    FirmwareCommand.DISABLE_GESTURE:         bytes([0x07, 0x08, 0x00]),

    # === Pressure (Pinch Force) ===
    FirmwareCommand.ENABLE_PRESSURE:         bytes([0x06, 0x01, 0x01]),
    FirmwareCommand.DISABLE_PRESSURE:        bytes([0x06, 0x01, 0x00]),

    # === Navigation (Air Mouse Deltas) ===
    FirmwareCommand.ENABLE_NAVIGATION:       bytes([0x07, 0x07, 0x01]),
    FirmwareCommand.DISABLE_NAVIGATION:      bytes([0x07, 0x07, 0x00]),

    # === Embedded Air Touch ===
    FirmwareCommand.ENABLE_EMBEDDED_AIR_TOUCH:   bytes([0x25, 0x01]),
    FirmwareCommand.DISABLE_EMBEDDED_AIR_TOUCH:  bytes([0x25, 0x00]),

    # === Device Queries ===
    FirmwareCommand.GET_FIRMWARE_VERSION:     bytes([0x01]),
    FirmwareCommand.GET_SERIAL_NUMBER:        bytes([0x02]),
    FirmwareCommand.GET_GENERAL_STATUS:       bytes([0x75, 0x01]),
    FirmwareCommand.GET_AIR_MOUSE_STATUS:     bytes([0x75, 0x02]),
    FirmwareCommand.BATTERY_INFORMATION:      bytes([0x94]),
    FirmwareCommand.GET_SCROLL_DIRECTION:     bytes([0x5a, 0x00]),
    FirmwareCommand.GET_MAPPER_MODE:          bytes([0x9a]),

    # === Secondary Device Management ===
    FirmwareCommand.GET_SECONDARY_DEVICES_LIST:  bytes([0x53, 0x00]),
    FirmwareCommand.PAIR_SECONDARY_DEVICE:       bytes([0x08, 0x00]),
    FirmwareCommand.UNPAIR_SECONDARY_DEVICE:     bytes([0x09, 0x00]),
    FirmwareCommand.CHANGE_SECONDARY_DEVICE:     bytes([0x47, 0x00]),

    # === Configuration Commands (templates - caller fills params) ===
    # SET_SAMPLE_TYPE: byte[1] = sample_type
    FirmwareCommand.SET_SAMPLE_TYPE:         bytes([0x22, 0x00]),
    # SEND_FIRMWARE_OUTPUT_TO: byte[1] = target, byte[2] = active (0/1)
    FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO: bytes([0x55, 0x00, 0x00]),
    # SET_DEVICE_MODE: byte[1] = mode_byte
    FirmwareCommand.SET_DEVICE_MODE:         bytes([0x43, 0x00]),
    # SET_BAND_MODE: byte[1] = mode_byte
    FirmwareCommand.SET_BAND_MODE:           bytes([0xa0, 0x00]),
    # SET_MAPPER_MODE: byte[1] = mapper_mode, byte[2] = 0
    FirmwareCommand.SET_MAPPER_MODE:         bytes([0x9a, 0x00, 0x00]),
    # RESET_MAPPER_MODE: fixed command
    FirmwareCommand.RESET_MAPPER_MODE:       bytes([0x9a, 0x01, 0x00]),
    # HAND_TYPE: byte[1] = hand (0=left, 1=right)
    FirmwareCommand.HAND_TYPE:               bytes([0x14, 0x00]),
    # OBJECT_SCALE: byte[1] = scale value
    FirmwareCommand.OBJECT_SCALE:            bytes([0x20, 0x00]),
    # BUTTON_COMMAND: byte[1] = button ordinal
    FirmwareCommand.BUTTON_COMMAND:          bytes([0x42, 0x00]),

    # === Air Mouse Commands ===
    # AIR_MOUSE_SPEED: 5-byte, byte[2]=speed_x, byte[4]=speed_y
    FirmwareCommand.AIR_MOUSE_SPEED:         bytes([0x44, 0x00, 0x00, 0x00, 0x00]),
    # RESET_AIR_MOUSE: 5-byte trigger
    FirmwareCommand.RESET_AIR_MOUSE:         bytes([0x46, 0x00, 0x00, 0x00, 0x00]),
    FirmwareCommand.RECENTER_IMU_CUBIC:      bytes([0x51, 0x00]),

    # === Keyboard/HID Commands ===
    # KEYBOARD_COMMAND: byte[1] = key_code, byte[2] = modifier
    FirmwareCommand.KEYBOARD_COMMAND:        bytes([0x45, 0x00, 0x00]),
    # UPDATE_HID_MAPPING: byte[1] = mapping_data, byte[2] = 0
    FirmwareCommand.UPDATE_HID_MAPPING:      bytes([0x92, 0x03, 0x00]),
    FirmwareCommand.GET_MOUSE_HID_MAPPER:    bytes([0x75, 0x03, 0x00]),
    FirmwareCommand.GET_KEYBOARD_HID_MAPPER: bytes([0x75, 0x03, 0x01]),

    # === Scroll ===
    # SCROLL_SPEED: byte[1] = speed, byte[2] = 0
    FirmwareCommand.SCROLL_SPEED:            bytes([0x58, 0x00, 0x00]),
    # SCROLL_DIRECTION: byte[1] = direction, byte[2] = 0
    FirmwareCommand.SCROLL_DIRECTION:        bytes([0x58, 0x01, 0x00]),
    # HID_FREQUENCY: byte[1] = freq_lo, byte[2] = 0
    FirmwareCommand.HID_FREQUENCY:           bytes([0x48, 0x07, 0x00]),

    # === System Commands ===
    FirmwareCommand.RESET_FUEL_GAUGE:        bytes([0x93, 0x00]),
    FirmwareCommand.STOP_ADVERTISING:        bytes([0x0a, 0x01]),
    FirmwareCommand.GENERIC_COMMAND:         bytes([0x00]),
    FirmwareCommand.SHIPPING_MODE:           bytes([0xff, 0x01]),
    FirmwareCommand.ENTER_TO_DFU_MODE:       bytes([0x01]),
}


def build_command(cmd: FirmwareCommand, **params) -> bytearray:
    """Build a command byte array from a template, filling in parameters.

    Examples:
        build_command(FirmwareCommand.ENABLE_SNC)
        build_command(FirmwareCommand.HAND_TYPE, hand=1)
        build_command(FirmwareCommand.AIR_MOUSE_SPEED, speed_x=5, speed_y=5)
        build_command(FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO, target=0, active=1)
    """
    template = bytearray(COMMAND_BYTES[cmd])

    if cmd == FirmwareCommand.HAND_TYPE and 'hand' in params:
        template[1] = params['hand'] & 0xFF
    elif cmd == FirmwareCommand.SET_DEVICE_MODE and 'mode' in params:
        template[1] = params['mode'] & 0xFF
    elif cmd == FirmwareCommand.SET_BAND_MODE and 'mode' in params:
        template[1] = params['mode'] & 0xFF
    elif cmd == FirmwareCommand.OBJECT_SCALE and 'scale' in params:
        template[1] = params['scale'] & 0xFF
    elif cmd == FirmwareCommand.BUTTON_COMMAND and 'button' in params:
        template[1] = params['button'] & 0xFF
    elif cmd == FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO:
        if 'target' in params:
            template[1] = params['target'] & 0xFF
        if 'active' in params:
            template[2] = 1 if params['active'] else 0
    elif cmd == FirmwareCommand.AIR_MOUSE_SPEED:
        if 'speed_x' in params:
            template[2] = params['speed_x'] & 0xFF
        if 'speed_y' in params:
            template[4] = params['speed_y'] & 0xFF
    elif cmd == FirmwareCommand.SET_MAPPER_MODE and 'mode' in params:
        template[1] = params['mode'] & 0xFF
    elif cmd == FirmwareCommand.KEYBOARD_COMMAND:
        if 'key' in params:
            template[1] = params['key'] & 0xFF
        if 'modifier' in params:
            template[2] = params['modifier'] & 0xFF
    elif cmd == FirmwareCommand.SCROLL_SPEED and 'speed' in params:
        template[1] = params['speed'] & 0xFF
    elif cmd == FirmwareCommand.SCROLL_DIRECTION and 'direction' in params:
        template[1] = params['direction'] & 0xFF
    elif cmd == FirmwareCommand.SET_SAMPLE_TYPE and 'sample_type' in params:
        template[1] = params['sample_type'] & 0xFF
    elif cmd == FirmwareCommand.HID_FREQUENCY and 'freq' in params:
        template[1] = params['freq'] & 0xFF

    return template


# Quick self-test
if __name__ == "__main__":
    print("Mudra Link Firmware Command Table")
    print("=" * 65)
    for cmd in FirmwareCommand:
        b = COMMAND_BYTES[cmd]
        hex_str = ' '.join(f'{x:02x}' for x in b)
        print(f"  {cmd.value:2d}  {cmd.name:<34s}  [{hex_str}]")

    print("\nBuild examples:")
    print(f"  ENABLE_SNC:       {build_command(FirmwareCommand.ENABLE_SNC).hex(' ')}")
    print(f"  HAND_TYPE(right): {build_command(FirmwareCommand.HAND_TYPE, hand=1).hex(' ')}")
    print(f"  MOUSE_SPEED(5,5): {build_command(FirmwareCommand.AIR_MOUSE_SPEED, speed_x=5, speed_y=5).hex(' ')}")
    print(f"  FW_OUTPUT(0,1):   {build_command(FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO, target=0, active=True).hex(' ')}")
