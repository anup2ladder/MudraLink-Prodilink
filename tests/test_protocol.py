"""Tests for prodilink.protocol - BLE constants and packet parsers."""
import struct
import pytest
from prodilink.protocol import (
    Service, Characteristic,
    GestureType, NavigationDirection,
    HandType, BandMode, MapperMode, ScrollDirection,
    SampleType, FirmwareTarget, DeviceMode, SecondDeviceType,
    ConnectionState, AirMouseButton, MessageType,
    BatteryInformation, parse_battery_information,
    parse_command_notification, parse_message_notification,
    parse_battery, parse_charging,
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


class TestNewEnums:
    def test_hand_type_left(self):
        assert HandType.LEFT == 0

    def test_hand_type_right(self):
        assert HandType.RIGHT == 1

    def test_band_mode_mudra_band(self):
        assert BandMode.MUDRA_BAND == 0

    def test_band_mode_mudra_link(self):
        assert BandMode.MUDRA_LINK == 1

    def test_mapper_mode_mouse(self):
        assert MapperMode.MOUSE == 0

    def test_mapper_mode_keyboard(self):
        assert MapperMode.KEYBOARD == 1

    def test_scroll_direction_normal(self):
        assert ScrollDirection.NORMAL == 0x00

    def test_scroll_direction_reverse(self):
        assert ScrollDirection.REVERSE == 0xFF

    def test_sample_type_16bit(self):
        assert SampleType.BIT_16 == 0

    def test_sample_type_24bit(self):
        assert SampleType.BIT_24 == 1

    def test_firmware_target_nav_to_app(self):
        assert FirmwareTarget.NAV_TO_APP == 0

    def test_firmware_target_nav_to_hid(self):
        assert FirmwareTarget.NAV_TO_HID == 1

    def test_firmware_target_gesture_to_hid(self):
        assert FirmwareTarget.GESTURE_TO_HID == 2

    def test_device_mode_iphone(self):
        assert DeviceMode.IPHONE == 1

    def test_device_mode_apple_tv(self):
        assert DeviceMode.APPLE_TV == 2

    def test_device_mode_mac(self):
        assert DeviceMode.MAC == 5

    def test_device_mode_custom(self):
        assert DeviceMode.CUSTOM == 7

    def test_device_mode_ipad(self):
        assert DeviceMode.IPAD == 8

    def test_device_mode_android(self):
        assert DeviceMode.ANDROID == 16

    def test_second_device_type_iphone(self):
        assert SecondDeviceType.IPHONE == 0

    def test_second_device_type_mac(self):
        assert SecondDeviceType.MAC == 1

    def test_second_device_type_apple_tv(self):
        assert SecondDeviceType.APPLE_TV == 2

    def test_second_device_type_ipad(self):
        assert SecondDeviceType.IPAD == 3

    def test_second_device_type_android(self):
        assert SecondDeviceType.ANDROID == 10

    def test_connection_state_connecting(self):
        assert ConnectionState.CONNECTING == 0

    def test_connection_state_failed(self):
        assert ConnectionState.FAILED == 1

    def test_connection_state_connected_by_os(self):
        assert ConnectionState.CONNECTED_BY_OS == 2

    def test_connection_state_connected(self):
        assert ConnectionState.CONNECTED == 3

    def test_connection_state_disconnecting(self):
        assert ConnectionState.DISCONNECTING == 4

    def test_connection_state_disconnected(self):
        assert ConnectionState.DISCONNECTED == 5

    def test_air_mouse_button_release(self):
        assert AirMouseButton.RELEASE == 0

    def test_air_mouse_button_press(self):
        assert AirMouseButton.PRESS == 1

    def test_message_type_air_mouse_calibration(self):
        assert MessageType.AIR_MOUSE_CALIBRATION_FINISHED == 3

    def test_message_type_secondary_device_paired(self):
        assert MessageType.SECONDARY_DEVICE_PAIRED == 6

    def test_message_type_secondary_device_unpaired(self):
        assert MessageType.SECONDARY_DEVICE_UNPAIRED == 7

    def test_message_type_secondary_device_changed(self):
        assert MessageType.SECONDARY_DEVICE_CHANGED == 8

    def test_message_type_secondary_device_action_failed(self):
        assert MessageType.SECONDARY_DEVICE_ACTION_FAILED == 9

    def test_message_type_secondary_device_list_init(self):
        assert MessageType.SECONDARY_DEVICE_LIST_INIT == 10

    def test_message_type_battery_information(self):
        assert MessageType.BATTERY_INFORMATION == 19


class TestBatteryInformation:
    def test_valid_22_byte_packet(self):
        data = bytearray(22)
        data[0] = 0x13
        data[1] = 80
        data[2] = 95
        struct.pack_into("<6h", data, 3, 12800, 2000, 640, 500, 12, 2100)
        data[15] = 1
        data[16] = 2
        data[17] = 3
        data[18] = 4
        data[19] = 5
        data[20] = 6
        data[21] = 7
        info = parse_battery_information(bytes(data))
        assert info is not None
        assert info.soc == 80
        assert info.age == 95
        assert abs(info.voltage - 12800 * 7.8125e-5) < 1e-6
        assert abs(info.capacity - 2000 * 0.005) < 1e-6
        assert abs(info.current - 640 * 0.0015625) < 1e-6
        assert abs(info.cycles - 500 * 0.01) < 1e-6
        assert info.time_minutes == 12 * 5
        assert abs(info.full_capacity - 2100 * 0.005) < 1e-6
        assert info.pmic_erc_flag == 1
        assert info.pmic_int_chg == 2
        assert info.pmic_int_glbl0 == 3
        assert info.pmic_int_glbl1 == 4
        assert info.pmic_stat_chg_a == 5
        assert info.pmic_stat_chg_b == 6
        assert info.pmic_stat_glbl == 7

    def test_short_packet_returns_none(self):
        assert parse_battery_information(bytes(10)) is None

    def test_exactly_21_bytes_returns_none(self):
        assert parse_battery_information(bytes(21)) is None

    def test_to_dict_keys(self):
        info = BatteryInformation(
            soc=50, age=90, voltage=1.0, capacity=10.0, current=0.5,
            cycles=1.23, time_minutes=60, full_capacity=10.5,
            pmic_erc_flag=0, pmic_int_chg=0, pmic_int_glbl0=0,
            pmic_int_glbl1=0, pmic_stat_chg_a=0, pmic_stat_chg_b=0,
            pmic_stat_glbl=0,
        )
        d = info.to_dict()
        assert set(d.keys()) == {
            "soc", "age", "voltage", "capacity", "current",
            "cycles", "time_minutes", "full_capacity",
        }

    def test_to_dict_rounded_values(self):
        info = BatteryInformation(
            soc=50, age=90, voltage=1.0000001, capacity=10.0005,
            current=0.50001, cycles=1.235, time_minutes=60,
            full_capacity=10.5005,
            pmic_erc_flag=0, pmic_int_chg=0, pmic_int_glbl0=0,
            pmic_int_glbl1=0, pmic_stat_chg_a=0, pmic_stat_chg_b=0,
            pmic_stat_glbl=0,
        )
        d = info.to_dict()
        assert d["voltage"] == round(1.0000001, 6)
        assert d["capacity"] == round(10.0005, 3)
        assert d["current"] == round(0.50001, 4)
        assert d["cycles"] == round(1.235, 2)
        assert d["full_capacity"] == round(10.5005, 3)

    def test_resolution_factors(self):
        data = bytearray(22)
        data[0] = 0x13
        data[1] = 0
        data[2] = 0
        struct.pack_into("<6h", data, 3, 1, 1, 1, 1, 1, 1)
        info = parse_battery_information(bytes(data))
        assert info is not None
        assert abs(info.voltage - 7.8125e-5) < 1e-10
        assert abs(info.capacity - 0.005) < 1e-10
        assert abs(info.current - 0.0015625) < 1e-10
        assert abs(info.cycles - 0.01) < 1e-10
        assert info.time_minutes == 5
        assert abs(info.full_capacity - 0.005) < 1e-10


class TestMessageNotificationParser:
    def test_battery_information_message(self):
        data = bytes([0x13]) + bytes(21)
        event, payload = parse_message_notification(data)
        assert event == "battery_information"
        assert isinstance(payload, BatteryInformation)

    def test_air_mouse_calibration(self):
        data = bytes([0x03])
        event, payload = parse_message_notification(data)
        assert event == "air_mouse_calibration_finished"
        assert payload is None

    def test_secondary_device_paired(self):
        data = bytes([0x06, 0x01])
        event, payload = parse_message_notification(data)
        assert event == "secondary_device_paired"
        assert payload == SecondDeviceType.MAC

    def test_secondary_device_unpaired(self):
        data = bytes([0x07, 0x00])
        event, payload = parse_message_notification(data)
        assert event == "secondary_device_unpaired"
        assert payload == SecondDeviceType.IPHONE

    def test_secondary_device_changed(self):
        data = bytes([0x08, 0x0A])
        event, payload = parse_message_notification(data)
        assert event == "secondary_device_changed"
        assert payload == SecondDeviceType.ANDROID

    def test_secondary_device_action_failed(self):
        data = bytes([0x09, 0x01, 0x00])
        event, payload = parse_message_notification(data)
        assert event == "secondary_device_action_failed"
        assert payload["device"] == SecondDeviceType.MAC
        assert payload["action"] == 0

    def test_secondary_device_list_init(self):
        data = bytes([0x0A])
        event, payload = parse_message_notification(data)
        assert event == "secondary_device_list_init"
        assert payload is None

    def test_unknown_message_type(self):
        data = bytes([0xFF])
        event, payload = parse_message_notification(data)
        assert event == "unknown_message"

    def test_empty_data(self):
        event, payload = parse_message_notification(bytes())
        assert event == "unknown_message"
