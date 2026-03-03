"""BLE protocol constants and packet parsers for Mudra Link.

All UUIDs, enums, and parsers extracted from the official Mudra SDKs.
See re/protocol/PROTOCOL_REFERENCE.md for full documentation.
"""
from dataclasses import dataclass
from enum import IntEnum
import struct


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


class _UnknownDirection:
    """Wrapper for unrecognized navigation direction bytes."""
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
    """A single 6-axis IMU reading (accelerometer + gyroscope)."""
    ax: float
    ay: float
    az: float
    gx: float
    gy: float
    gz: float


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


def parse_command_notification(data: bytes) -> tuple:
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

    # Feature group command echoes — device confirming enable/disable state.
    # 0x06 = SNC/pressure family, 0x07 = IMU/gesture/nav family.
    # Sub-type values are small (0x00-0x0f); larger values are different packet types.
    if tag in (0x06, 0x07) and len(data) >= 3 and data[1] <= 0x0f:
        return ("feature_state", {"group": tag, "sub": data[1], "enabled": data[2] != 0})

    # Other 0x06/0x07 packets with larger sub-types (firmware state broadcasts)
    if tag in (0x06, 0x07):
        return ("firmware_broadcast", {"group": tag, "data": list(data)})

    return ("unknown", data)


def parse_battery(data: bytes) -> int:
    """Parse battery level (0-100)."""
    return data[0] if data else 0


def parse_charging(data: bytes) -> bool:
    """Parse charging state."""
    return data[0] == CHARGING_TRUE if data else False


def parse_firmware_version(data: bytes) -> str:
    """Parse firmware version string."""
    return data.decode("utf-8", errors="ignore")


def parse_serial_part(data: bytes, side: str) -> int:
    """Parse a serial number component (right or left)."""
    try:
        hex_str = data.decode("utf-8", errors="ignore")
        value = int(hex_str, 16)
    except (ValueError, UnicodeDecodeError):
        value = 0
    if side == "left":
        return value * 1_000_000
    return value
