"""Tests for prodilink.commands - firmware command builder."""
import pytest
from prodilink.commands import CommandBuilder, COMMAND_BYTES, FirmwareCommand


class TestCommandTable:
    def test_all_commands_present(self):
        assert len(COMMAND_BYTES) == 54

    def test_all_enum_values_have_bytes(self):
        for cmd in FirmwareCommand:
            assert cmd in COMMAND_BYTES, f"Missing bytes for {cmd.name}"

    def test_known_stop_advertising(self):
        """Validated against Python SDK: STOP_ADVERTISING_BYTES = bytes([0x0a, 0x01])"""
        assert COMMAND_BYTES[FirmwareCommand.STOP_ADVERTISING] == bytes([0x0a, 0x01])

    def test_known_reset_fuel_gauge(self):
        """Validated against Python SDK: RESET_FUEL_GAUGE_BYTES = bytes([0x93, 0x00])"""
        assert COMMAND_BYTES[FirmwareCommand.RESET_FUEL_GAUGE] == bytes([0x93, 0x00])


class TestEnableDisablePairs:
    """Enable/disable commands use 3-byte format: [group, sub_type, 0x01/0x00]."""

    def test_snc_enable_disable(self):
        assert CommandBuilder.enable_snc() == bytes([0x06, 0x00, 0x01])
        assert CommandBuilder.disable_snc() == bytes([0x06, 0x00, 0x00])

    def test_gesture_enable_disable(self):
        assert CommandBuilder.enable_gesture() == bytes([0x07, 0x08, 0x01])
        assert CommandBuilder.disable_gesture() == bytes([0x07, 0x08, 0x00])

    def test_pressure_enable_disable(self):
        assert CommandBuilder.enable_pressure() == bytes([0x06, 0x01, 0x01])
        assert CommandBuilder.disable_pressure() == bytes([0x06, 0x01, 0x00])

    def test_navigation_enable_disable(self):
        assert CommandBuilder.enable_navigation() == bytes([0x07, 0x07, 0x01])
        assert CommandBuilder.disable_navigation() == bytes([0x07, 0x07, 0x00])

    def test_imu_gyro_enable_disable(self):
        assert CommandBuilder.enable_imu_gyro() == bytes([0x07, 0x02, 0x01])
        assert CommandBuilder.disable_imu_gyro() == bytes([0x07, 0x02, 0x00])

    def test_imu_acc_enable_disable(self):
        assert CommandBuilder.enable_imu_acc() == bytes([0x07, 0x03, 0x01])
        assert CommandBuilder.disable_imu_acc() == bytes([0x07, 0x03, 0x00])

    def test_imu_quaternion_enable_disable(self):
        assert CommandBuilder.enable_imu_quaternion() == bytes([0x07, 0x01, 0x01])
        assert CommandBuilder.disable_imu_quaternion() == bytes([0x07, 0x01, 0x00])

    def test_imu_norm_enable_disable(self):
        assert CommandBuilder.enable_imu_norm() == bytes([0x07, 0x00, 0x01])
        assert CommandBuilder.disable_imu_norm() == bytes([0x07, 0x00, 0x00])

    def test_air_touch_enable_disable(self):
        assert CommandBuilder.enable_air_touch() == bytes([0x25, 0x01])
        assert CommandBuilder.disable_air_touch() == bytes([0x25, 0x00])


class TestFeatureGroups:
    """Verify feature group byte encoding: 0x06=SNC/pressure, 0x07=IMU/gesture/nav."""

    def test_snc_group(self):
        assert CommandBuilder.enable_snc()[0] == 0x06
        assert CommandBuilder.enable_pressure()[0] == 0x06

    def test_imu_group(self):
        assert CommandBuilder.enable_imu_gyro()[0] == 0x07
        assert CommandBuilder.enable_imu_acc()[0] == 0x07
        assert CommandBuilder.enable_gesture()[0] == 0x07
        assert CommandBuilder.enable_navigation()[0] == 0x07


class TestParameterizedCommands:
    def test_set_hand_left(self):
        cmd = CommandBuilder.set_hand(0)
        assert cmd == bytes([0x14, 0x00])

    def test_set_hand_right(self):
        cmd = CommandBuilder.set_hand(1)
        assert cmd == bytes([0x14, 0x01])

    def test_set_firmware_target(self):
        cmd = CommandBuilder.set_firmware_target(1, True)
        assert cmd == bytes([0x55, 0x01, 0x01])

    def test_set_firmware_target_inactive(self):
        cmd = CommandBuilder.set_firmware_target(0, False)
        assert cmd == bytes([0x55, 0x00, 0x00])

    def test_set_air_mouse_speed(self):
        cmd = CommandBuilder.set_air_mouse_speed(5, 8)
        assert cmd == bytes([0x44, 0x00, 0x05, 0x00, 0x08])

    def test_set_band_mode_link(self):
        cmd = CommandBuilder.set_band_mode(1)
        assert cmd == bytes([0xa0, 0x01])

    def test_set_mapper_mode_keyboard(self):
        """Mapper mode template is [0x9a, DD, MM] — byte[1] is sub-cmd (0=set, 1=reset), mode in byte[2]."""
        cmd = CommandBuilder.set_mapper_mode(1)
        assert cmd == bytes([0x9a, 0x00, 0x01])
        # Byte[1] must stay 0x00 (set discriminator)
        assert cmd[1] == 0x00

    def test_set_scroll_speed(self):
        """Scroll speed template is [0x58, 0x00, SS] — speed goes in byte[2]."""
        cmd = CommandBuilder.set_scroll_speed(3)
        assert cmd == bytes([0x58, 0x00, 0x03])
        # Byte[1] must stay 0x00 (discriminator from scroll_direction)
        assert cmd[1] == 0x00

    def test_set_scroll_direction(self):
        """Scroll direction template is [0x58, 0x01, DD] — direction goes in byte[2]."""
        cmd = CommandBuilder.set_scroll_direction(0xFF)
        assert cmd == bytes([0x58, 0x01, 0xFF])
        # Byte[1] must stay 0x01 (discriminator from scroll_speed)
        assert cmd[1] == 0x01

    def test_set_scroll_direction_zero(self):
        cmd = CommandBuilder.set_scroll_direction(0)
        assert cmd == bytes([0x58, 0x01, 0x00])

    def test_send_keyboard_command(self):
        cmd = CommandBuilder.send_keyboard_command(0x04, 0x02)  # 'a' with shift
        assert cmd == bytes([0x45, 0x04, 0x02])


class TestQueryCommands:
    def test_get_general_status(self):
        assert CommandBuilder.get_general_status() == bytes([0x75, 0x01])

    def test_get_airmouse_status(self):
        assert CommandBuilder.get_airmouse_status() == bytes([0x75, 0x02])

    def test_request_battery_info(self):
        assert CommandBuilder.request_battery_info() == bytes([0x94])

    def test_get_battery_info_alias(self):
        assert CommandBuilder.get_battery_info() == bytes([0x94])
        assert CommandBuilder.get_battery_info() == CommandBuilder.request_battery_info()

    def test_get_mapper_mode(self):
        assert CommandBuilder.get_mapper_mode() == bytes([0x9a])

    def test_get_secondary_devices_list(self):
        assert CommandBuilder.get_secondary_devices_list() == bytes([0x53, 0x00])

    def test_get_scroll_direction(self):
        assert CommandBuilder.get_scroll_direction() == bytes([0x5a, 0x00])


class TestSecondaryDeviceCommands:
    def test_pair_secondary_device_iphone(self):
        cmd = CommandBuilder.pair_secondary_device(0)
        assert cmd == bytes([0x08, 0x00])

    def test_pair_secondary_device_android(self):
        cmd = CommandBuilder.pair_secondary_device(10)
        assert cmd == bytes([0x08, 0x0a])

    def test_unpair_secondary_device(self):
        cmd = CommandBuilder.unpair_secondary_device(1)
        assert cmd == bytes([0x09, 0x01])

    def test_change_secondary_device(self):
        cmd = CommandBuilder.change_secondary_device(3)
        assert cmd == bytes([0x47, 0x03])


class TestNewParameterizedCommands:
    def test_set_sample_type_16bit(self):
        cmd = CommandBuilder.set_sample_type(0)
        assert cmd == bytes([0x22, 0x00])

    def test_set_sample_type_24bit(self):
        cmd = CommandBuilder.set_sample_type(1)
        assert cmd == bytes([0x22, 0x01])

    def test_set_object_scale(self):
        cmd = CommandBuilder.set_object_scale(128)
        assert cmd == bytes([0x20, 0x80])

    def test_set_object_scale_zero(self):
        cmd = CommandBuilder.set_object_scale(0)
        assert cmd == bytes([0x20, 0x00])

    def test_set_button_command(self):
        cmd = CommandBuilder.set_button_command(5)
        assert cmd == bytes([0x42, 0x05])


class TestSystemCommands:
    def test_enter_dfu(self):
        assert CommandBuilder.enter_dfu() == bytes([0x01])

    def test_enter_shipping_mode(self):
        cmd = CommandBuilder.enter_shipping_mode()
        assert cmd == bytes([0xff, 0x01])

    def test_reset_fuel_gauge(self):
        assert CommandBuilder.reset_fuel_gauge() == bytes([0x93, 0x00])

    def test_stop_advertising(self):
        assert CommandBuilder.stop_advertising() == bytes([0x0a, 0x01])

    def test_reset_air_mouse(self):
        cmd = CommandBuilder.reset_air_mouse()
        assert len(cmd) == 5
        assert cmd[0] == 0x46

    def test_recenter_imu(self):
        assert CommandBuilder.recenter_imu() == bytes([0x51, 0x00])


class TestDFUCollision:
    def test_dfu_and_firmware_version_collision_documented(self):
        """Both map to [0x01] - this test documents the known collision."""
        assert CommandBuilder.enter_dfu() == bytes([0x01])
        assert COMMAND_BYTES[FirmwareCommand.GET_FIRMWARE_VERSION] == bytes([0x01])


class TestPinchPressureCommands:
    def test_enable_pinch_pressure(self):
        """Pinch pressure is in the 0x06 group (SNC/pressure family)."""
        cmd = CommandBuilder.enable_pinch_pressure()
        assert cmd[0] == 0x06  # SNC/pressure group
        assert cmd[2] == 0x01  # enable flag

    def test_disable_pinch_pressure(self):
        cmd = CommandBuilder.disable_pinch_pressure()
        assert cmd[0] == 0x06
        assert cmd[2] == 0x00  # disable flag

    def test_enable_disable_pair(self):
        """Enable and disable should differ only in byte[2]."""
        en = CommandBuilder.enable_pinch_pressure()
        dis = CommandBuilder.disable_pinch_pressure()
        assert en[:2] == dis[:2]
        assert en[2] == 0x01 and dis[2] == 0x00


class TestCommandImmutability:
    def test_builder_returns_new_bytes(self):
        """Ensure calling a builder twice returns independent copies."""
        a = CommandBuilder.set_hand(0)
        b = CommandBuilder.set_hand(1)
        assert a != b
        assert a == bytes([0x14, 0x00])
        assert b == bytes([0x14, 0x01])
