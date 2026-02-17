"""Tests for prodilink.device - MudraLink high-level API."""
import pytest
from unittest.mock import MagicMock
from prodilink.device import MudraLink
from prodilink.protocol import GestureType, NavigationDirection, Characteristic


def _make_device():
    """Create a MudraLink with a mock BLE device."""
    mock_ble = MagicMock()
    mock_ble.name = "Mudra Link Test"
    mock_ble.address = "AA:BB:CC:DD:EE:FF"
    return MudraLink(mock_ble)


class TestDeviceProperties:
    def test_name(self):
        d = _make_device()
        assert d.name == "Mudra Link Test"

    def test_address(self):
        d = _make_device()
        assert d.address == "AA:BB:CC:DD:EE:FF"

    def test_not_connected_initially(self):
        d = _make_device()
        assert d.is_connected is False

    def test_initial_state(self):
        d = _make_device()
        assert d.battery_level == 0
        assert d.is_charging is False
        assert d.firmware_version == ""
        assert d.serial_number == 0


class TestGestureDispatch:
    def test_tap_fires_gesture_callback(self):
        d = _make_device()
        received = []

        @d.on_gesture
        def handler(gesture):
            received.append(gesture)

        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x00]))
        assert received == [GestureType.TAP]

    def test_tap_also_fires_button_press(self):
        d = _make_device()
        buttons = []

        @d.on_button
        def handler(state):
            buttons.append(state)

        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x00]))
        assert buttons == ["press"]

    def test_double_tap(self):
        d = _make_device()
        received = []
        d.on_gesture(lambda g: received.append(g))
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x01]))
        assert received == [GestureType.DOUBLE_TAP]

    def test_twist(self):
        d = _make_device()
        received = []
        d.on_gesture(lambda g: received.append(g))
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x02]))
        assert received == [GestureType.TWIST]


class TestPressureDispatch:
    def test_pressure_callback(self):
        d = _make_device()
        received = []

        @d.on_pressure
        def handler(value):
            received.append(value)

        d._handle_command(Characteristic.COMMAND, bytearray([0x60, 0x32]))
        assert received == [0.50]

    def test_no_callback_no_error(self):
        d = _make_device()
        # Should not raise even with no callback registered
        d._handle_command(Characteristic.COMMAND, bytearray([0x60, 0x64]))


class TestNavigationDispatch:
    def test_nav_delta(self):
        d = _make_device()
        received = []

        @d.on_nav_delta
        def handler(dx, dy):
            received.append((dx, dy))

        d._handle_command(Characteristic.COMMAND, bytearray([0x64, 0x05, 0x00, 0x0A, 0x00]))
        assert received == [(5, 10)]

    def test_nav_direction(self):
        d = _make_device()
        received = []

        @d.on_nav_direction
        def handler(direction):
            received.append(direction)

        d._handle_command(Characteristic.COMMAND, bytearray([0x65, 0x01]))
        assert received == [NavigationDirection.RIGHT]


class TestButtonDispatch:
    def test_button_release(self):
        d = _make_device()
        received = []

        @d.on_button
        def handler(state):
            received.append(state)

        d._handle_command(Characteristic.COMMAND, bytearray([0x59, 0x01]))
        assert received == ["release"]


class TestBatteryDispatch:
    def test_battery_notification(self):
        d = _make_device()
        received = []

        @d.on_battery_changed
        def handler(level):
            received.append(level)

        d._handle_battery(Characteristic.BATTERY, bytearray([85]))
        assert d.battery_level == 85
        assert received == [85]


class TestChargingDispatch:
    def test_charging_notification(self):
        d = _make_device()
        received = []

        @d.on_charging_changed
        def handler(charging):
            received.append(charging)

        d._handle_charging(Characteristic.CHARGING_STATE, bytearray([0x7b]))
        assert d.is_charging is True
        assert received == [True]


class TestRawDataDispatch:
    def test_raw_snc(self):
        d = _make_device()
        received = []
        d.on_raw_snc(lambda data: received.append(data))
        d._handle_snc(Characteristic.SNC, bytearray([0x01, 0x02, 0x03]))
        assert received == [bytes([0x01, 0x02, 0x03])]

    def test_raw_imu(self):
        d = _make_device()
        received = []
        d.on_raw_imu(lambda data: received.append(data))
        d._handle_imu(Characteristic.IMU, bytearray([0xAA, 0xBB]))
        assert received == [bytes([0xAA, 0xBB])]

    def test_no_snc_callback_no_error(self):
        d = _make_device()
        d._handle_snc(Characteristic.SNC, bytearray([0x01]))


class TestStatusUpdate:
    def test_general_status_updates_device(self):
        d = _make_device()
        data = [0] * 26
        data[0] = 0x01
        data[13] = 1  # gesture enabled
        d._handle_command(Characteristic.COMMAND, bytearray(data))
        assert d.status.is_gesture_enabled is True

    def test_airmouse_status_updates_device(self):
        d = _make_device()
        data = [0] * 18
        data[0] = 0x02
        data[9] = 1  # left hand
        d._handle_command(Characteristic.COMMAND, bytearray(data))
        assert d.status.hand == "left"


class TestDisconnect:
    def test_disconnect_callback(self):
        d = _make_device()
        called = []

        @d.on_disconnect
        def handler():
            called.append(True)

        d._handle_disconnect()
        assert called == [True]
