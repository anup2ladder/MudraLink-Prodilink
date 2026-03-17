"""BLE protocol constants and packet parsers for Mudra Link.

All UUIDs, enums, and parsers extracted from the official Mudra SDKs.
See re/protocol/PROTOCOL_REFERENCE.md for full documentation.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
import struct
from typing import Any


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


class HandType(IntEnum):
    LEFT = 0
    RIGHT = 1


class BandMode(IntEnum):
    MUDRA_BAND = 0
    MUDRA_LINK = 1


class MapperMode(IntEnum):
    MOUSE = 0
    KEYBOARD = 1


class ScrollDirection(IntEnum):
    NORMAL = 0x00
    REVERSE = 0xFF


class SampleType(IntEnum):
    BIT_16 = 0
    BIT_24 = 1


class FirmwareTarget(IntEnum):
    NAV_TO_APP = 0
    NAV_TO_HID = 1
    GESTURE_TO_HID = 2


class DeviceMode(IntEnum):
    IPHONE = 1
    APPLE_TV = 2
    MAC = 5
    CUSTOM = 7
    IPAD = 8
    ANDROID = 16


class SecondDeviceType(IntEnum):
    IPHONE = 0
    MAC = 1
    APPLE_TV = 2
    IPAD = 3
    ANDROID = 10


class ConnectionState(IntEnum):
    CONNECTING = 0
    FAILED = 1
    CONNECTED_BY_OS = 2
    CONNECTED = 3
    DISCONNECTING = 4
    DISCONNECTED = 5


class AirMouseButton(IntEnum):
    RELEASE = 0
    PRESS = 1


class MessageType(IntEnum):
    AIR_MOUSE_CALIBRATION_FINISHED = 3
    SECONDARY_DEVICE_PAIRED = 6
    SECONDARY_DEVICE_UNPAIRED = 7
    SECONDARY_DEVICE_CHANGED = 8
    SECONDARY_DEVICE_ACTION_FAILED = 9
    SECONDARY_DEVICE_LIST_INIT = 10
    BATTERY_INFORMATION = 19


class _UnknownDirection:
    __slots__ = ("value",)

    def __init__(self, value: int):
        self.value = value

    @property
    def name(self) -> str:
        return f"UNKNOWN_{self.value}"

    def __repr__(self) -> str:
        return f"NavigationDirection.UNKNOWN_{self.value}"

    def __int__(self) -> int:
        return self.value


class GeneralStatusIndex:
    """Byte indexes into the general status array (notification byte[0] = 0x01)."""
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
    """Byte indexes into the air mouse status array (notification byte[0] = 0x02)."""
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

# IMU data: 6 signed-16-bit LE values per sample (ax, ay, az, gx, gy, gz)
IMU_SAMPLE_SIZE = 12  # 6 axes * 2 bytes each


@dataclass(slots=True)
class IMUSample:
    ax: float
    ay: float
    az: float
    gx: float
    gy: float
    gz: float


# Resolution factors from BatteryInformation.java in official Android SDK.
_VOLTAGE_RES = 7.8125e-5
_CAPACITY_RES = 0.005
_CURRENT_RES = 0.0015625
_CYCLES_RES = 0.01
_TIME_MULTIPLIER = 5
_BATTERY_INFO_MIN_LENGTH = 22


@dataclass(slots=True)
class BatteryInformation:
    """Detailed battery metrics parsed from MESSAGE characteristic (byte[0] == 0x13).

    Resolution factors extracted from Android SDK BatteryInformation.java:
      voltage: raw * 7.8125e-5 V
      capacity/full_capacity: raw * 0.005 mAh
      current: raw * 0.0015625 mA
      cycles: raw * 0.01
      time_minutes: raw * 5
    """
    soc: int
    age: int
    voltage: float
    capacity: float
    current: float
    cycles: float
    time_minutes: int
    full_capacity: float
    pmic_erc_flag: int
    pmic_int_chg: int
    pmic_int_glbl0: int
    pmic_int_glbl1: int
    pmic_stat_chg_a: int
    pmic_stat_chg_b: int
    pmic_stat_glbl: int

    def to_dict(self) -> dict[str, int | float]:
        return {
            "soc": self.soc,
            "age": self.age,
            "voltage": round(self.voltage, 6),
            "capacity": round(self.capacity, 3),
            "current": round(self.current, 4),
            "cycles": round(self.cycles, 2),
            "time_minutes": self.time_minutes,
            "full_capacity": round(self.full_capacity, 3),
        }


def parse_battery_information(data: bytes) -> BatteryInformation | None:
    """Parse a 22-byte battery information payload from MESSAGE characteristic.

    Byte layout (little-endian shorts at offsets 3-14, unsigned bytes elsewhere):
      [0] = message type (0x13 = BATTERY_INFORMATION)
      [1] = SOC, [2] = age
      [3:5] = voltage (signed16 LE), [5:7] = capacity, [7:9] = current
      [9:11] = cycles, [11:13] = time, [13:15] = full_capacity
      [15-21] = PMIC register values (unsigned bytes)
    """
    if len(data) < _BATTERY_INFO_MIN_LENGTH:
        return None
    soc = data[1]
    age = data[2]
    # Voltage, capacity, cycles, time, full_capacity are unsigned;
    # current is signed (negative = discharging, positive = charging).
    voltage_raw, capacity_raw = struct.unpack_from("<2H", data, 3)
    current_raw = struct.unpack_from("<h", data, 7)[0]
    cycles_raw, time_raw, fullcap_raw = struct.unpack_from("<3H", data, 9)
    voltage = voltage_raw * _VOLTAGE_RES
    capacity = capacity_raw * _CAPACITY_RES
    current = current_raw * _CURRENT_RES
    cycles = cycles_raw * _CYCLES_RES
    time_minutes = time_raw * _TIME_MULTIPLIER
    full_capacity = fullcap_raw * _CAPACITY_RES
    return BatteryInformation(
        soc=soc, age=age, voltage=voltage, capacity=capacity,
        current=current, cycles=cycles, time_minutes=time_minutes,
        full_capacity=full_capacity,
        pmic_erc_flag=data[15], pmic_int_chg=data[16],
        pmic_int_glbl0=data[17], pmic_int_glbl1=data[18],
        pmic_stat_chg_a=data[19], pmic_stat_chg_b=data[20],
        pmic_stat_glbl=data[21],
    )


def parse_imu_packet(data: bytes) -> list[IMUSample]:
    """Parse an IMU notification into one or more IMUSample objects.

    Each sample is 12 bytes: 6 signed-16-bit LE values (ax, ay, az, gx, gy, gz).
    A single BLE notification may contain multiple samples.
    Returns empty list for short/malformed packets.
    """
    if len(data) < IMU_SAMPLE_SIZE:
        return []

    samples = []
    offset = 0
    while offset + IMU_SAMPLE_SIZE <= len(data):
        values = struct.unpack_from("<6h", data, offset)
        samples.append(IMUSample(
            ax=float(values[0]),
            ay=float(values[1]),
            az=float(values[2]),
            gx=float(values[3]),
            gy=float(values[4]),
            gz=float(values[5]),
        ))
        offset += IMU_SAMPLE_SIZE

    return samples


def _signed16(low: int, high: int) -> int:
    """Convert two bytes (little-endian) to a signed 16-bit integer."""
    value = (high << 8) | low
    if value & 0x8000:
        value -= 0x10000
    return value


def parse_command_notification(data: bytes) -> tuple[str, Any]:
    """Parse a notification from the COMMAND characteristic.

    Returns (event_type, payload) tuple.
    """
    if len(data) < 1:
        return ("unknown", data)

    tag = data[0]

    if tag == 0x59 and len(data) >= 2 and data[1] == 0x01:
        return ("button", "release")

    if tag == 0x61 and len(data) >= 2:
        try:
            gesture = GestureType(data[1])
        except ValueError:
            gesture = data[1]
        return ("gesture", gesture)

    if tag == 0x60 and len(data) >= 2:
        return ("pressure", data[1] / 100.0)

    if tag == 0x64 and len(data) >= 5:
        dx = _signed16(data[1], data[2])
        dy = _signed16(data[3], data[4])
        return ("navigation_delta", (dx, dy))

    if tag == 0x65 and len(data) >= 2:
        try:
            direction = NavigationDirection(data[1])
        except ValueError:
            direction = _UnknownDirection(data[1])
        return ("navigation_direction", direction)

    if tag == 0x01 and len(data) >= 2:
        return ("general_status", list(data))

    if tag == 0x02 and len(data) >= 2:
        return ("airmouse_status", list(data))

    if tag == 0x0a and len(data) >= 2 and data[1] == 0x01:
        return ("stop_advertising", None)

    if tag == 0x63:
        return ("firmware_crash", None)

    if tag == 0x22:
        return ("sample_type_changed", None)

    if tag == 0xbb and len(data) >= 2 and data[1] == 0x01:
        return ("band_connected", True)

    if tag == 0x03 and len(data) == 122:
        return ("mapper_data", data)

    if tag == 0x93 and len(data) >= 2 and data[1] == 0x00:
        return ("fuel_gauge_reset", None)

    # Battery info command ack — device confirming it received the request.
    # Actual battery data arrives on the MESSAGE characteristic.
    if tag == 0x94:
        return ("battery_info_ack", None)

    # Feature group command echoes — device confirming enable/disable state.
    # 0x06 = SNC/pressure family, 0x07 = IMU/gesture/nav family.
    # Sub-type values are small (0x00-0x0f); larger values are different packet types.
    if tag in (0x06, 0x07) and len(data) >= 3 and data[1] <= 0x0f:
        return ("feature_state", {"group": tag, "sub": data[1], "enabled": data[2] != 0})

    # Other 0x06/0x07 packets with larger sub-types (firmware state broadcasts)
    if tag in (0x06, 0x07):
        return ("firmware_broadcast", {"group": tag, "data": list(data)})

    return ("unknown", data)


def parse_message_notification(data: bytes) -> tuple[str, Any]:
    """Parse a notification from the MESSAGE characteristic.

    Returns (event_type, payload) tuple. The MESSAGE characteristic carries
    secondary device events, air mouse calibration, and detailed battery info.
    Byte layout extracted from BlePeripheral.getMessageReceived() in Android SDK.
    """
    if len(data) < 1:
        return ("unknown_message", data)

    try:
        msg_type = MessageType(data[0])
    except ValueError:
        return ("unknown_message", data)

    if msg_type == MessageType.BATTERY_INFORMATION:
        info = parse_battery_information(data)
        return ("battery_information", info)

    if msg_type == MessageType.AIR_MOUSE_CALIBRATION_FINISHED:
        return ("air_mouse_calibration_finished", None)

    if msg_type == MessageType.SECONDARY_DEVICE_PAIRED:
        device_id = data[1] if len(data) > 1 else 0
        try:
            device_type = SecondDeviceType(device_id)
        except ValueError:
            device_type = device_id
        return ("secondary_device_paired", device_type)

    if msg_type == MessageType.SECONDARY_DEVICE_UNPAIRED:
        device_id = data[1] if len(data) > 1 else 0
        try:
            device_type = SecondDeviceType(device_id)
        except ValueError:
            device_type = device_id
        return ("secondary_device_unpaired", device_type)

    if msg_type == MessageType.SECONDARY_DEVICE_CHANGED:
        device_id = data[1] if len(data) > 1 else 0
        try:
            device_type = SecondDeviceType(device_id)
        except ValueError:
            device_type = device_id
        return ("secondary_device_changed", device_type)

    if msg_type == MessageType.SECONDARY_DEVICE_ACTION_FAILED:
        device_id = data[1] if len(data) > 1 else 0
        action_id = data[2] if len(data) > 2 else 0
        try:
            device_type = SecondDeviceType(device_id)
        except ValueError:
            device_type = device_id
        return ("secondary_device_action_failed", {"device": device_type, "action": action_id})

    if msg_type == MessageType.SECONDARY_DEVICE_LIST_INIT:
        return ("secondary_device_list_init", None)

    return ("unknown_message", data)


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
