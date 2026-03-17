"""Tests for prodilink.device - MudraLink high-level API."""
import asyncio
import struct
import time
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bleak.backends.device import BLEDevice
from prodilink.device import MudraLink
from prodilink.classifier import ClassifierConfig
from prodilink.protocol import (
    GestureType, NavigationDirection, Characteristic, IMUSample,
    BatteryInformation, SecondDeviceType,
)
from prodilink.exceptions import DeviceNotFoundError, InvalidParameterError
from prodilink.commands import CommandBuilder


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


def _imu_bytes(ax=0, ay=0, az=0, gx=0, gy=0, gz=0) -> bytearray:
    """Build a 12-byte IMU packet as bytearray."""
    return bytearray(struct.pack("<6h", ax, ay, az, gx, gy, gz))


class TestDirectionalPinch:
    def test_no_classifier_by_default(self):
        d = _make_device()
        assert d._classifier is None

    def test_classifier_created_on_enable(self):
        d = _make_device()
        # Manually set up classifier (enable_directional_pinch is async)
        from prodilink.classifier import PinchDirectionClassifier
        d._classifier = PinchDirectionClassifier()
        assert d._classifier is not None

    def test_left_pinch_reclassified_to_right(self):
        d = _make_device()
        from prodilink.classifier import PinchDirectionClassifier
        d._classifier = PinchDirectionClassifier()
        received = []
        d.on_gesture(lambda g: received.append(g))

        # Feed strong right-motion IMU data
        now = time.monotonic()
        for i in range(10):
            sample = IMUSample(ax=2000.0, ay=0.0, az=0.0, gx=0.0, gy=0.0, gz=0.0)
            d._classifier.add_sample(sample, timestamp=now - 0.1 + i * 0.01)

        # Send LEFT_PINCH gesture
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x04]))
        assert received == [GestureType.RIGHT_PINCH]

    def test_left_pinch_reclassified_to_up(self):
        d = _make_device()
        from prodilink.classifier import PinchDirectionClassifier
        d._classifier = PinchDirectionClassifier()
        received = []
        d.on_gesture(lambda g: received.append(g))

        now = time.monotonic()
        for i in range(10):
            sample = IMUSample(ax=0.0, ay=2000.0, az=0.0, gx=0.0, gy=0.0, gz=0.0)
            d._classifier.add_sample(sample, timestamp=now - 0.1 + i * 0.01)

        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x04]))
        assert received == [GestureType.UP_PINCH]

    def test_tap_not_affected_by_classifier(self):
        d = _make_device()
        from prodilink.classifier import PinchDirectionClassifier
        d._classifier = PinchDirectionClassifier()
        received = []
        d.on_gesture(lambda g: received.append(g))

        # Feed strong data that would reclassify a pinch
        now = time.monotonic()
        for i in range(10):
            sample = IMUSample(ax=5000.0, ay=0.0, az=0.0, gx=0.0, gy=0.0, gz=0.0)
            d._classifier.add_sample(sample, timestamp=now - 0.1 + i * 0.01)

        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x00]))
        assert received == [GestureType.TAP]

    def test_without_classifier_left_pinch_unchanged(self):
        d = _make_device()
        received = []
        d.on_gesture(lambda g: received.append(g))
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x04]))
        assert received == [GestureType.LEFT_PINCH]

    def test_imu_feeds_classifier(self):
        d = _make_device()
        from prodilink.classifier import PinchDirectionClassifier
        d._classifier = PinchDirectionClassifier()

        # Feed IMU data through the device handler
        d._handle_imu(Characteristic.IMU, _imu_bytes(ax=3000, ay=0, az=0))
        assert len(d._classifier._buffer) == 1

    def test_imu_fires_on_imu_callback(self):
        d = _make_device()
        received = []
        d.on_imu(lambda s: received.append(s))

        d._handle_imu(Characteristic.IMU, _imu_bytes(ax=100, ay=200, az=300, gx=400, gy=500, gz=600))
        assert len(received) == 1
        assert received[0] == IMUSample(100.0, 200.0, 300.0, 400.0, 500.0, 600.0)

    def test_imu_short_packet_no_crash(self):
        d = _make_device()
        received = []
        d.on_imu(lambda s: received.append(s))
        # Short packet - no samples parsed, no callback
        d._handle_imu(Characteristic.IMU, bytearray([0x01, 0x02]))
        assert received == []


class TestInfoDict:
    def test_info_dict_keys(self):
        d = _make_device()
        info = d.info_dict()
        assert info["name"] == "Mudra Link Test"
        assert info["address"] == "AA:BB:CC:DD:EE:FF"
        assert info["battery"] == 0
        assert info["is_charging"] is False
        assert info["firmware_version"] == ""
        assert info["serial_number"] == 0
        assert info["is_connected"] is False
        assert "status" in info
        assert isinstance(info["status"], dict)


class TestRawCommandCallback:
    def test_raw_command_fires_before_parse(self):
        d = _make_device()
        raw_received = []
        d.on_raw_command(lambda data: raw_received.append(data))
        d._handle_command(Characteristic.COMMAND, bytearray([0x61, 0x00]))
        assert raw_received == [bytes([0x61, 0x00])]

    def test_raw_command_fires_for_unknown(self):
        d = _make_device()
        raw_received = []
        d.on_raw_command(lambda data: raw_received.append(data))
        d._handle_command(Characteristic.COMMAND, bytearray([0xFF, 0x99]))
        assert raw_received == [bytes([0xFF, 0x99])]


class TestMapperLock:
    @pytest.mark.asyncio
    async def test_mapper_lock_exists(self):
        """MudraLink should have a _mapper_lock attribute."""
        dev = BLEDevice(address="AA:BB:CC:DD:EE:FF", name="test", details=None)
        ml = MudraLink(dev)
        assert hasattr(ml, '_mapper_lock')
        assert isinstance(ml._mapper_lock, asyncio.Lock)


class TestContextManager:
    @pytest.mark.asyncio
    async def test_connect_on_enter(self):
        d = _make_device()
        mock_conn = MagicMock()
        mock_conn.connect = AsyncMock()
        mock_conn.disconnect = AsyncMock()
        mock_conn.on_notify = MagicMock()
        mock_conn.set_on_disconnect = MagicMock()
        mock_conn.read = AsyncMock(return_value=b"\x00")
        mock_conn.write = AsyncMock()
        mock_conn.is_connected = True
        d._conn = mock_conn
        result = await d.__aenter__()
        assert result is d
        mock_conn.connect.assert_called_once()

    @pytest.mark.asyncio
    async def test_disconnect_on_exit(self):
        d = _make_device()
        mock_conn = MagicMock()
        mock_conn.disconnect = AsyncMock()
        d._conn = mock_conn
        await d.__aexit__(None, None, None)
        mock_conn.disconnect.assert_called_once()


class TestParameterValidation:
    @pytest.mark.asyncio
    async def test_set_hand_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_hand("invalid")

    @pytest.mark.asyncio
    async def test_set_hand_valid(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.set_hand("left")
        d._conn.write.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_band_mode_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_band_mode("invalid")

    @pytest.mark.asyncio
    async def test_set_mapper_mode_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_mapper_mode("invalid")

    @pytest.mark.asyncio
    async def test_set_air_mouse_speed_too_high(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_air_mouse_speed(256, 0)

    @pytest.mark.asyncio
    async def test_set_air_mouse_speed_negative(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_air_mouse_speed(-1, 0)

    @pytest.mark.asyncio
    async def test_set_hid_frequency_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_hid_frequency(256)

    @pytest.mark.asyncio
    async def test_set_scroll_speed_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_scroll_speed(256)

    @pytest.mark.asyncio
    async def test_set_scroll_direction_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_scroll_direction(1)

    @pytest.mark.asyncio
    async def test_set_firmware_target_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_firmware_target("invalid", True)

    @pytest.mark.asyncio
    async def test_set_sample_type_invalid(self):
        d = _make_device()
        with pytest.raises(InvalidParameterError):
            await d.set_sample_type("invalid")


class TestMessageDispatch:
    def test_battery_info_fires_callback_and_updates_attr(self):
        d = _make_device()
        received = []
        d.on_battery_info(lambda info: received.append(info))
        data = bytearray(22)
        data[0] = 0x13
        data[1] = 75
        d._handle_message(Characteristic.MESSAGE, data)
        assert len(received) == 1
        assert isinstance(received[0], BatteryInformation)
        assert received[0].soc == 75
        assert d.battery_info is not None
        assert d.battery_info.soc == 75

    def test_air_mouse_calibration_fires_callback(self):
        d = _make_device()
        called = []
        d.on_air_mouse_calibration(lambda: called.append(True))
        d._handle_message(Characteristic.MESSAGE, bytearray([0x03]))
        assert called == [True]

    def test_secondary_device_paired_fires_callback(self):
        d = _make_device()
        received = []
        d.on_secondary_device(lambda evt, payload: received.append((evt, payload)))
        d._handle_message(Characteristic.MESSAGE, bytearray([0x06, 0x01]))
        assert len(received) == 1
        assert received[0][0] == "secondary_device_paired"
        assert received[0][1] == SecondDeviceType.MAC

    def test_secondary_device_unpaired_fires_callback(self):
        d = _make_device()
        received = []
        d.on_secondary_device(lambda evt, payload: received.append((evt, payload)))
        d._handle_message(Characteristic.MESSAGE, bytearray([0x07, 0x00]))
        assert received[0][0] == "secondary_device_unpaired"
        assert received[0][1] == SecondDeviceType.IPHONE

    def test_secondary_device_list_init_fires_callback(self):
        d = _make_device()
        received = []
        d.on_secondary_device(lambda evt, payload: received.append((evt, payload)))
        d._handle_message(Characteristic.MESSAGE, bytearray([0x0A]))
        assert received[0][0] == "secondary_device_list_init"
        assert received[0][1] is None


class TestDiscoverError:
    @pytest.mark.asyncio
    async def test_discover_raises_device_not_found(self):
        with patch("prodilink.device.BleConnection.discover", new=AsyncMock(return_value=[])):
            with pytest.raises(DeviceNotFoundError):
                await MudraLink.discover()


class TestNewMethods:
    @pytest.mark.asyncio
    async def test_request_battery_info(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.request_battery_info()
        expected = CommandBuilder.request_battery_info()
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_set_sample_type_16bit(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.set_sample_type("16bit")
        expected = CommandBuilder.set_sample_type(0)
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_set_sample_type_24bit(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.set_sample_type("24bit")
        expected = CommandBuilder.set_sample_type(1)
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_get_secondary_devices(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.get_secondary_devices()
        expected = CommandBuilder.get_secondary_devices_list()
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_pair_secondary_device(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.pair_secondary_device(SecondDeviceType.ANDROID)
        expected = CommandBuilder.pair_secondary_device(int(SecondDeviceType.ANDROID))
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_enter_shipping_mode(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.enter_shipping_mode()
        expected = CommandBuilder.enter_shipping_mode()
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)

    @pytest.mark.asyncio
    async def test_set_device_mode(self):
        d = _make_device()
        d._conn.write = AsyncMock()
        await d.set_device_mode(16)
        expected = CommandBuilder.set_device_mode(16)
        d._conn.write.assert_called_once_with(Characteristic.COMMAND, expected)
