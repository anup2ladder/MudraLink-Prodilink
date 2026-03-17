"""Firmware command builder for Mudra Link.

Command byte arrays extracted from libMudraAndroid.so ARM64 binary.
Function: Mudra::Computation::FirmwareCommands::getCommandBytes() @ 0xc34f8
Source: MudraAndroidSDK.aar → jni/arm64-v8a/libMudraAndroid.so

See re/firmware_commands.py for full extraction details and methodology.
See re/RE_METHODOLOGY.md for reproducible extraction process.
"""
from __future__ import annotations

from enum import IntEnum


class FirmwareCommand(IntEnum):
    """Firmware command opcodes."""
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
    AIR_MOUSE_SPEED = 32
    RESET_AIR_MOUSE = 33
    OBJECT_SCALE = 34
    RECENTER_IMU_CUBIC = 35
    STOP_ADVERTISING = 36
    BUTTON_COMMAND = 37
    KEYBOARD_COMMAND = 38
    HAND_TYPE = 39
    GENERIC_COMMAND = 40
    SHIPPING_MODE = 41
    BATTERY_INFORMATION = 42
    UPDATE_HID_MAPPING = 43
    GET_MOUSE_HID_MAPPER = 44
    GET_KEYBOARD_HID_MAPPER = 45
    ENTER_TO_DFU_MODE = 46
    SCROLL_SPEED = 47
    HID_FREQUENCY = 48
    SCROLL_DIRECTION = 49
    GET_SCROLL_DIRECTION = 50
    GET_MAPPER_MODE = 51
    ENABLE_PINCH_PRESSURE = 52
    DISABLE_PINCH_PRESSURE = 53


# ============================================================================
# COMMAND BYTE TABLE - Extracted from native binary disassembly
# ============================================================================
#
# Format patterns:
#   1-byte:  [cmd_id]                    - trigger/query commands
#   2-byte:  [cmd_id, param]             - commands with one parameter
#   3-byte:  [cmd_id, sub_type, enable]  - enable/disable with sub-type
#   5-byte:  [cmd_id, p1, p2, p3, p4]   - multi-parameter commands
#
# For 3-byte enable/disable pairs:
#   byte[0] = feature group (0x06=SNC/pressure, 0x07=IMU/gesture/nav)
#   byte[1] = sub-feature index
#   byte[2] = 0x01 (enable) or 0x00 (disable)
# ============================================================================

COMMAND_BYTES: dict[FirmwareCommand, bytes] = {
    # SNC (Surface Nerve Conductance / sEMG)
    FirmwareCommand.ENABLE_SNC:              bytes([0x06, 0x00, 0x01]),
    FirmwareCommand.DISABLE_SNC:             bytes([0x06, 0x00, 0x00]),

    # IMU Streams
    FirmwareCommand.ENABLE_IMU_NORM:         bytes([0x07, 0x00, 0x01]),
    FirmwareCommand.DISABLE_IMU_NORM:        bytes([0x07, 0x00, 0x00]),
    FirmwareCommand.ENABLE_IMU_QUATERNION:   bytes([0x07, 0x01, 0x01]),
    FirmwareCommand.DISABLE_IMU_QUATERNION:  bytes([0x07, 0x01, 0x00]),
    FirmwareCommand.ENABLE_IMU_GYRO:         bytes([0x07, 0x02, 0x01]),
    FirmwareCommand.DISABLE_IMU_GYRO:        bytes([0x07, 0x02, 0x00]),
    FirmwareCommand.ENABLE_IMU_ACC_RAW:      bytes([0x07, 0x03, 0x01]),
    FirmwareCommand.DISABLE_IMU_ACC_RAW:     bytes([0x07, 0x03, 0x00]),

    # Gesture Recognition
    FirmwareCommand.ENABLE_GESTURE:          bytes([0x07, 0x08, 0x01]),
    FirmwareCommand.DISABLE_GESTURE:         bytes([0x07, 0x08, 0x00]),

    # Pressure (Pinch Force)
    FirmwareCommand.ENABLE_PRESSURE:         bytes([0x06, 0x01, 0x01]),
    FirmwareCommand.DISABLE_PRESSURE:        bytes([0x06, 0x01, 0x00]),

    # Pinch Pressure (0x06 group, sub-type 0x02 — follows SNC=0x00, Pressure=0x01)
    # TODO: verify exact bytes on device — pattern inferred from SDK opcodes 53/54
    FirmwareCommand.ENABLE_PINCH_PRESSURE:   bytes([0x06, 0x02, 0x01]),
    FirmwareCommand.DISABLE_PINCH_PRESSURE:  bytes([0x06, 0x02, 0x00]),

    # Navigation (Air Mouse Deltas)
    FirmwareCommand.ENABLE_NAVIGATION:       bytes([0x07, 0x07, 0x01]),
    FirmwareCommand.DISABLE_NAVIGATION:      bytes([0x07, 0x07, 0x00]),

    # Embedded Air Touch
    FirmwareCommand.ENABLE_EMBEDDED_AIR_TOUCH:   bytes([0x25, 0x01]),
    FirmwareCommand.DISABLE_EMBEDDED_AIR_TOUCH:  bytes([0x25, 0x00]),

    # Device Queries
    FirmwareCommand.GET_FIRMWARE_VERSION:     bytes([0x01]),
    FirmwareCommand.GET_SERIAL_NUMBER:        bytes([0x02]),
    FirmwareCommand.GET_GENERAL_STATUS:       bytes([0x75, 0x01]),
    FirmwareCommand.GET_AIR_MOUSE_STATUS:     bytes([0x75, 0x02]),
    FirmwareCommand.BATTERY_INFORMATION:      bytes([0x94]),
    FirmwareCommand.GET_SCROLL_DIRECTION:     bytes([0x5a, 0x00]),
    FirmwareCommand.GET_MAPPER_MODE:          bytes([0x9a]),

    # Secondary Device Management
    FirmwareCommand.GET_SECONDARY_DEVICES_LIST:  bytes([0x53, 0x00]),
    FirmwareCommand.PAIR_SECONDARY_DEVICE:       bytes([0x08, 0x00]),
    FirmwareCommand.UNPAIR_SECONDARY_DEVICE:     bytes([0x09, 0x00]),
    FirmwareCommand.CHANGE_SECONDARY_DEVICE:     bytes([0x47, 0x00]),

    # Configuration Commands (templates - caller fills params)
    FirmwareCommand.SET_SAMPLE_TYPE:         bytes([0x22, 0x00]),
    FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO: bytes([0x55, 0x00, 0x00]),
    FirmwareCommand.SET_DEVICE_MODE:         bytes([0x43, 0x00]),
    FirmwareCommand.SET_BAND_MODE:           bytes([0xa0, 0x00]),
    # NOTE: RE extraction found [0x9a, 0x01, 0x00] labeled "RESET_MAPPER_MODE" but
    # this is identical to SET_MAPPER_MODE(mode=1) = keyboard. Likely a misidentified
    # command — "set keyboard mode" was labeled as "reset." Removed to prevent bugs.
    FirmwareCommand.SET_MAPPER_MODE:         bytes([0x9a, 0x00, 0x00]),
    FirmwareCommand.HAND_TYPE:               bytes([0x14, 0x00]),
    FirmwareCommand.OBJECT_SCALE:            bytes([0x20, 0x00]),
    FirmwareCommand.BUTTON_COMMAND:          bytes([0x42, 0x00]),

    # Air Mouse Commands
    FirmwareCommand.AIR_MOUSE_SPEED:         bytes([0x44, 0x00, 0x00, 0x00, 0x00]),
    FirmwareCommand.RESET_AIR_MOUSE:         bytes([0x46, 0x00, 0x00, 0x00, 0x00]),
    FirmwareCommand.RECENTER_IMU_CUBIC:      bytes([0x51, 0x00]),

    # Keyboard/HID Commands
    FirmwareCommand.KEYBOARD_COMMAND:        bytes([0x45, 0x00, 0x00]),
    FirmwareCommand.UPDATE_HID_MAPPING:      bytes([0x92, 0x03, 0x00]),
    FirmwareCommand.GET_MOUSE_HID_MAPPER:    bytes([0x75, 0x03, 0x00]),
    FirmwareCommand.GET_KEYBOARD_HID_MAPPER: bytes([0x75, 0x03, 0x01]),

    # Scroll
    FirmwareCommand.SCROLL_SPEED:            bytes([0x58, 0x00, 0x00]),
    FirmwareCommand.SCROLL_DIRECTION:        bytes([0x58, 0x01, 0x00]),
    FirmwareCommand.HID_FREQUENCY:           bytes([0x48, 0x07, 0x00]),

    # System Commands
    FirmwareCommand.RESET_FUEL_GAUGE:        bytes([0x93, 0x00]),
    FirmwareCommand.STOP_ADVERTISING:        bytes([0x0a, 0x01]),
    FirmwareCommand.GENERIC_COMMAND:         bytes([0x00]),
    FirmwareCommand.SHIPPING_MODE:           bytes([0xff, 0x01]),
    # TODO: verify - collides with GET_FIRMWARE_VERSION [0x01], needs device testing
    FirmwareCommand.ENTER_TO_DFU_MODE:       bytes([0x01]),
}


def _cmd(command: FirmwareCommand) -> bytearray:
    """Get a mutable copy of a command's byte template."""
    return bytearray(COMMAND_BYTES[command])


class CommandBuilder:
    """Builds firmware command byte arrays for writing to BLE COMMAND characteristic."""

    # --- SNC ---
    @staticmethod
    def enable_snc() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_SNC))

    @staticmethod
    def disable_snc() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_SNC))

    # --- IMU ---
    @staticmethod
    def enable_imu_norm() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_IMU_NORM))

    @staticmethod
    def disable_imu_norm() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_IMU_NORM))

    @staticmethod
    def enable_imu_quaternion() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_IMU_QUATERNION))

    @staticmethod
    def disable_imu_quaternion() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_IMU_QUATERNION))

    @staticmethod
    def enable_imu_gyro() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_IMU_GYRO))

    @staticmethod
    def disable_imu_gyro() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_IMU_GYRO))

    @staticmethod
    def enable_imu_acc() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_IMU_ACC_RAW))

    @staticmethod
    def disable_imu_acc() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_IMU_ACC_RAW))

    # --- Gesture ---
    @staticmethod
    def enable_gesture() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_GESTURE))

    @staticmethod
    def disable_gesture() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_GESTURE))

    # --- Pressure ---
    @staticmethod
    def enable_pressure() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_PRESSURE))

    @staticmethod
    def disable_pressure() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_PRESSURE))

    # --- Pinch Pressure ---
    @staticmethod
    def enable_pinch_pressure() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_PINCH_PRESSURE))

    @staticmethod
    def disable_pinch_pressure() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_PINCH_PRESSURE))

    # --- Navigation ---
    @staticmethod
    def enable_navigation() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_NAVIGATION))

    @staticmethod
    def disable_navigation() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_NAVIGATION))

    # --- Air Touch ---
    @staticmethod
    def enable_air_touch() -> bytes:
        return bytes(_cmd(FirmwareCommand.ENABLE_EMBEDDED_AIR_TOUCH))

    @staticmethod
    def disable_air_touch() -> bytes:
        return bytes(_cmd(FirmwareCommand.DISABLE_EMBEDDED_AIR_TOUCH))

    # --- Queries ---
    @staticmethod
    def get_general_status() -> bytes:
        return bytes(_cmd(FirmwareCommand.GET_GENERAL_STATUS))

    @staticmethod
    def get_airmouse_status() -> bytes:
        return bytes(_cmd(FirmwareCommand.GET_AIR_MOUSE_STATUS))

    @staticmethod
    def request_battery_info() -> bytes:
        return bytes(_cmd(FirmwareCommand.BATTERY_INFORMATION))

    # Backward compat alias
    get_battery_info = request_battery_info

    @staticmethod
    def get_mapper_mode() -> bytes:
        return bytes(_cmd(FirmwareCommand.GET_MAPPER_MODE))

    @staticmethod
    def get_secondary_devices_list() -> bytes:
        return bytes(_cmd(FirmwareCommand.GET_SECONDARY_DEVICES_LIST))

    @staticmethod
    def get_scroll_direction() -> bytes:
        return bytes(_cmd(FirmwareCommand.GET_SCROLL_DIRECTION))

    # --- Secondary Device Management ---
    @staticmethod
    def pair_secondary_device(device_id: int) -> bytes:
        cmd = _cmd(FirmwareCommand.PAIR_SECONDARY_DEVICE)
        cmd[1] = device_id & 0xFF
        return bytes(cmd)

    @staticmethod
    def unpair_secondary_device(device_id: int) -> bytes:
        cmd = _cmd(FirmwareCommand.UNPAIR_SECONDARY_DEVICE)
        cmd[1] = device_id & 0xFF
        return bytes(cmd)

    @staticmethod
    def change_secondary_device(device_id: int) -> bytes:
        cmd = _cmd(FirmwareCommand.CHANGE_SECONDARY_DEVICE)
        cmd[1] = device_id & 0xFF
        return bytes(cmd)

    # --- Configuration ---
    @staticmethod
    def set_hand(hand: int) -> bytes:
        """Set hand type. 0=left, 1=right."""
        cmd = _cmd(FirmwareCommand.HAND_TYPE)
        cmd[1] = hand & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_sample_type(sample_type: int) -> bytes:
        cmd = _cmd(FirmwareCommand.SET_SAMPLE_TYPE)
        cmd[1] = sample_type & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_object_scale(scale: int) -> bytes:
        cmd = _cmd(FirmwareCommand.OBJECT_SCALE)
        cmd[1] = scale & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_button_command(button: int) -> bytes:
        cmd = _cmd(FirmwareCommand.BUTTON_COMMAND)
        cmd[1] = button & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_band_mode(mode: int) -> bytes:
        """Set band mode. 0=mudra_band, 1=mudra_link."""
        cmd = _cmd(FirmwareCommand.SET_BAND_MODE)
        cmd[1] = mode & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_device_mode(mode: int) -> bytes:
        cmd = _cmd(FirmwareCommand.SET_DEVICE_MODE)
        cmd[1] = mode & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_firmware_target(target: int, active: bool) -> bytes:
        """Set firmware output routing. target: 0=nav_to_app, 1=nav_to_hid, 2=gesture_to_hid."""
        cmd = _cmd(FirmwareCommand.SEND_FIRMWARE_OUTPUT_TO)
        cmd[1] = target & 0xFF
        cmd[2] = 1 if active else 0
        return bytes(cmd)

    @staticmethod
    def set_air_mouse_speed(speed_x: int, speed_y: int) -> bytes:
        cmd = _cmd(FirmwareCommand.AIR_MOUSE_SPEED)
        cmd[2] = speed_x & 0xFF
        cmd[4] = speed_y & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_mapper_mode(mode: int) -> bytes:
        """Set mapper mode. 0=mouse, 1=keyboard."""
        cmd = _cmd(FirmwareCommand.SET_MAPPER_MODE)
        cmd[2] = mode & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_scroll_speed(speed: int) -> bytes:
        cmd = _cmd(FirmwareCommand.SCROLL_SPEED)
        cmd[2] = speed & 0xFF
        return bytes(cmd)

    @staticmethod
    def set_scroll_direction(direction: int) -> bytes:
        cmd = _cmd(FirmwareCommand.SCROLL_DIRECTION)
        cmd[2] = direction & 0xFF
        return bytes(cmd)

    @staticmethod
    def send_keyboard_command(key: int, modifier: int = 0) -> bytes:
        cmd = _cmd(FirmwareCommand.KEYBOARD_COMMAND)
        cmd[1] = key & 0xFF
        cmd[2] = modifier & 0xFF
        return bytes(cmd)

    @staticmethod
    def get_mouse_hid_mapper() -> bytes:
        """Request the current mouse HID mapper data (triggers 122-byte response)."""
        return bytes(_cmd(FirmwareCommand.GET_MOUSE_HID_MAPPER))

    @staticmethod
    def get_keyboard_hid_mapper() -> bytes:
        """Request the current keyboard HID mapper data (triggers 122-byte response)."""
        return bytes(_cmd(FirmwareCommand.GET_KEYBOARD_HID_MAPPER))

    @staticmethod
    def update_hid_mapping(data: bytes) -> bytes:
        """Write HID mapping data to the device.

        Template [0x92, 0x03, 0x00]: byte[2] is a placeholder.
        prefix[:2] extracts [0x92, 0x03] (command + sub-command),
        caller's data is appended as the payload.
        """
        prefix = _cmd(FirmwareCommand.UPDATE_HID_MAPPING)
        return bytes(prefix[:2]) + data

    @staticmethod
    def set_hid_frequency(freq: int) -> bytes:
        """Set HID report frequency."""
        cmd = _cmd(FirmwareCommand.HID_FREQUENCY)
        cmd[2] = freq & 0xFF
        return bytes(cmd)

    # --- System ---
    @staticmethod
    def enter_dfu() -> bytes:
        """Enter DFU mode. WARNING: byte [0x01] collides with GET_FIRMWARE_VERSION."""
        import logging
        logging.getLogger("prodilink.commands").warning(
            "enter_dfu() sends [0x01] which collides with GET_FIRMWARE_VERSION. "
            "This command is unverified - use with caution."
        )
        return bytes(_cmd(FirmwareCommand.ENTER_TO_DFU_MODE))

    @staticmethod
    def enter_shipping_mode() -> bytes:
        """WARNING: Puts device into shipping mode. May require factory reset to recover."""
        import logging
        logging.getLogger("prodilink.commands").warning(
            "enter_shipping_mode() puts the device into deep sleep shipping mode. "
            "The device may become unresponsive until factory reset."
        )
        return bytes(_cmd(FirmwareCommand.SHIPPING_MODE))

    @staticmethod
    def reset_fuel_gauge() -> bytes:
        return bytes(_cmd(FirmwareCommand.RESET_FUEL_GAUGE))

    @staticmethod
    def stop_advertising() -> bytes:
        return bytes(_cmd(FirmwareCommand.STOP_ADVERTISING))

    @staticmethod
    def reset_air_mouse() -> bytes:
        return bytes(_cmd(FirmwareCommand.RESET_AIR_MOUSE))

    @staticmethod
    def recenter_imu() -> bytes:
        return bytes(_cmd(FirmwareCommand.RECENTER_IMU_CUBIC))
