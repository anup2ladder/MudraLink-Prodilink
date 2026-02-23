"""Tests for prodilink.protocol - BLE constants and packet parsers."""
import pytest
from prodilink.protocol import (
    Service, Characteristic,
    GestureType, NavigationDirection,
    parse_command_notification, parse_battery, parse_charging,
    parse_firmware_version, parse_serial_part,
)


class TestServiceUUIDs:
    def test_command_service(self):
        assert Service.COMMAND == "0000fff0-0000-1000-8000-00805f9b34fb"

    def test_battery_service(self):
        assert Service.BATTERY == "0000180f-0000-1000-8000-00805f9b34fb"

    def test_dfu_service(self):
        assert Service.DFU == "0000fe59-0000-1000-8000-00805f9b34fb"

    def test_information_service(self):
        assert Service.INFORMATION == "0000180a-0000-1000-8000-00805f9b34fb"


class TestCharacteristicUUIDs:
    def test_snc(self):
        assert Characteristic.SNC == "0000fff4-0000-1000-8000-00805f9b34fb"

    def test_imu(self):
        assert Characteristic.IMU == "0000fff5-0000-1000-8000-00805f9b34fb"

    def test_command(self):
        assert Characteristic.COMMAND == "0000fff1-0000-1000-8000-00805f9b34fb"

    def test_battery(self):
        assert Characteristic.BATTERY == "00002a19-0000-1000-8000-00805f9b34fb"


class TestGestureParser:
    def test_tap(self):
        assert parse_command_notification(bytes([0x61, 0x00])) == ("gesture", GestureType.TAP)

    def test_double_tap(self):
        assert parse_command_notification(bytes([0x61, 0x01])) == ("gesture", GestureType.DOUBLE_TAP)

    def test_twist(self):
        assert parse_command_notification(bytes([0x61, 0x02])) == ("gesture", GestureType.TWIST)

    def test_double_twist(self):
        assert parse_command_notification(bytes([0x61, 0x03])) == ("gesture", GestureType.DOUBLE_TWIST)

    def test_unknown_gesture_value(self):
        event, payload = parse_command_notification(bytes([0x61, 0xFE]))
        assert event == "gesture"
        assert payload == 0xFE


class TestPressureParser:
    def test_zero(self):
        assert parse_command_notification(bytes([0x60, 0x00])) == ("pressure", 0.0)

    def test_fifty_percent(self):
        assert parse_command_notification(bytes([0x60, 0x32])) == ("pressure", 0.50)

    def test_full(self):
        assert parse_command_notification(bytes([0x60, 0x64])) == ("pressure", 1.0)


class TestNavigationParser:
    def test_positive_deltas(self):
        result = parse_command_notification(bytes([0x64, 0x0a, 0x00, 0x14, 0x00]))
        assert result == ("navigation_delta", (10, 20))

    def test_negative_delta_x(self):
        # -10 as signed16 LE: 0xFFF6 -> bytes [0xF6, 0xFF]
        result = parse_command_notification(bytes([0x64, 0xF6, 0xFF, 0x14, 0x00]))
        assert result == ("navigation_delta", (-10, 20))

    def test_both_negative(self):
        # -1 as signed16 LE: 0xFFFF -> [0xFF, 0xFF]
        result = parse_command_notification(bytes([0x64, 0xFF, 0xFF, 0xFF, 0xFF]))
        assert result == ("navigation_delta", (-1, -1))

    def test_direction(self):
        result = parse_command_notification(bytes([0x65, 0x01]))
        assert result == ("navigation_direction", NavigationDirection.RIGHT)

    def test_direction_left(self):
        result = parse_command_notification(bytes([0x65, 0x02]))
        assert result == ("navigation_direction", NavigationDirection.LEFT)


class TestButtonParser:
    def test_release(self):
        assert parse_command_notification(bytes([0x59, 0x01])) == ("button", "release")


class TestStatusParser:
    def test_general_status(self):
        data = bytes([0x01] + [0] * 25)
        event, payload = parse_command_notification(data)
        assert event == "general_status"

    def test_airmouse_status(self):
        data = bytes([0x02] + [0] * 17)
        event, payload = parse_command_notification(data)
        assert event == "airmouse_status"


class TestSystemEvents:
    def test_stop_advertising(self):
        assert parse_command_notification(bytes([0x0a, 0x01])) == ("stop_advertising", None)

    def test_firmware_crash(self):
        assert parse_command_notification(bytes([0x63])) == ("firmware_crash", None)

    def test_sample_type_changed(self):
        assert parse_command_notification(bytes([0x22])) == ("sample_type_changed", None)

    def test_band_connected(self):
        assert parse_command_notification(bytes([0xbb, 0x01])) == ("band_connected", True)

    def test_fuel_gauge_reset(self):
        assert parse_command_notification(bytes([0x93, 0x00])) == ("fuel_gauge_reset", None)

    def test_unknown_packet(self):
        event, payload = parse_command_notification(bytes([0xDE, 0xAD]))
        assert event == "unknown"

    def test_empty_packet(self):
        assert parse_command_notification(bytes()) == ("unknown", bytes())


class TestNavigationDirectionFallback:
    def test_unknown_direction_has_name(self):
        """Unknown direction values should have a .name property, not crash."""
        event, payload = parse_command_notification(bytes([0x65, 0x0B]))  # 11 = unknown
        assert event == "navigation_direction"
        assert hasattr(payload, 'name')
        assert "UNKNOWN" in payload.name


class TestBatteryParser:
    def test_battery_level(self):
        assert parse_battery(bytes([66])) == 66

    def test_battery_empty(self):
        assert parse_battery(bytes()) == 0

    def test_battery_full(self):
        assert parse_battery(bytes([100])) == 100


class TestChargingParser:
    def test_charging(self):
        assert parse_charging(bytes([0x7b])) is True

    def test_not_charging(self):
        assert parse_charging(bytes([0x00])) is False

    def test_empty(self):
        assert parse_charging(bytes()) is False


class TestFirmwareVersionParser:
    def test_version_string(self):
        assert parse_firmware_version(b"1.2.3") == "1.2.3"

    def test_longer_version(self):
        assert parse_firmware_version(b"2.10.0-beta") == "2.10.0-beta"


class TestSerialParser:
    def test_right_part(self):
        assert parse_serial_part(b"00FF", "right") == 0xFF

    def test_left_part(self):
        assert parse_serial_part(b"0001", "left") == 1_000_000

    def test_invalid_hex(self):
        assert parse_serial_part(b"ZZZZ", "right") == 0
