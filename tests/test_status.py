"""Tests for prodilink.status - firmware status parser."""
import pytest
from prodilink.status import FirmwareStatus


class TestGeneralStatus:
    def test_all_disabled_by_default(self):
        status = FirmwareStatus()
        assert status.is_snc_enabled is False
        assert status.is_gesture_enabled is False
        assert status.is_navigation_enabled is False
        assert status.is_pressure_enabled is False

    def test_parse_general_status(self):
        data = [0] * 26
        data[0] = 0x01
        data[12] = 1  # navigation
        data[13] = 1  # gesture
        data[19] = 0  # snc disabled
        data[23] = 1  # pressure

        status = FirmwareStatus()
        status.update(bytes(data))

        assert status.is_navigation_enabled is True
        assert status.is_gesture_enabled is True
        assert status.is_snc_enabled is False
        assert status.is_pressure_enabled is True

    def test_imu_flags(self):
        data = [0] * 26
        data[0] = 0x01
        data[2] = 1  # quaternion
        data[3] = 1  # acc
        data[4] = 1  # gyro

        status = FirmwareStatus()
        status.update(bytes(data))

        assert status.is_quaternion_enabled is True
        assert status.is_acc_enabled is True
        assert status.is_gyro_enabled is True

    def test_air_touch(self):
        data = [0] * 26
        data[0] = 0x01
        data[25] = 1

        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.is_air_touch_enabled is True

    def test_pinch_pressure(self):
        data = [0] * 26
        data[0] = 0x01
        data[20] = 1

        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.is_pinch_pressure_enabled is True


class TestAirMouseStatus:
    def test_defaults_before_update(self):
        status = FirmwareStatus()
        assert status.mapper_mode is None
        assert status.hand is None
        assert status.band_mode is None
        assert status.pointer_speed == (0, 0)

    def test_parse_airmouse_status(self):
        data = [0] * 18
        data[0] = 0x02
        data[2] = 1   # nav to HID
        data[3] = 0   # nav to app
        data[5] = 1   # keyboard mapper
        data[9] = 1   # left hand
        data[17] = 1  # mudra link

        status = FirmwareStatus()
        status.update(bytes(data))

        assert status.is_nav_to_hid_enabled is True
        assert status.is_nav_to_app_enabled is False
        assert status.mapper_mode == "keyboard"
        assert status.hand == "left"
        assert status.band_mode == "mudra_link"

    def test_pointer_speed(self):
        data = [0] * 18
        data[0] = 0x02
        data[10] = 5  # speed x
        data[11] = 8  # speed y

        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.pointer_speed == (5, 8)

    def test_scroll_and_hid(self):
        data = [0] * 18
        data[0] = 0x02
        data[14] = 60   # hid frequency
        data[15] = 3    # scroll speed

        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.hid_frequency == 60
        assert status.scroll_speed == 3

    def test_gesture_to_hid(self):
        data = [0] * 18
        data[0] = 0x02
        data[4] = 1

        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.is_gesture_to_hid_enabled is True


class TestStatusUpdate:
    def test_empty_data_ignored(self):
        status = FirmwareStatus()
        status.update(bytes())
        assert status.is_snc_enabled is False

    def test_unknown_tag_ignored(self):
        status = FirmwareStatus()
        status.update(bytes([0xFF, 0x01, 0x02]))
        assert status._general is None
        assert status._airmouse is None

    def test_multiple_updates(self):
        status = FirmwareStatus()

        general = [0] * 26
        general[0] = 0x01
        general[13] = 1
        status.update(bytes(general))
        assert status.is_gesture_enabled is True

        airmouse = [0] * 18
        airmouse[0] = 0x02
        airmouse[9] = 1
        status.update(bytes(airmouse))
        assert status.hand == "left"
        # General status should still be intact
        assert status.is_gesture_enabled is True


class TestStatusDict:
    def test_empty_status_dict(self):
        s = FirmwareStatus()
        d = s.to_dict()
        assert isinstance(d, dict)
        assert d["is_gesture_enabled"] is False
        assert d["hand"] is None

    def test_populated_status_dict(self):
        s = FirmwareStatus()
        general = [0] * 26
        general[0] = 0x01
        general[13] = 1  # gesture
        general[19] = 1  # snc
        s.update(bytes(general))
        airmouse = [0] * 18
        airmouse[0] = 0x02
        airmouse[9] = 1  # left hand
        airmouse[5] = 1  # keyboard
        s.update(bytes(airmouse))
        d = s.to_dict()
        assert d["is_gesture_enabled"] is True
        assert d["is_snc_enabled"] is True
        assert d["hand"] == "left"
        assert d["mapper_mode"] == "keyboard"


class TestStatusNoneDefaults:
    def test_hand_none_before_update(self):
        status = FirmwareStatus()
        assert status.hand is None

    def test_mapper_mode_none_before_update(self):
        status = FirmwareStatus()
        assert status.mapper_mode is None

    def test_band_mode_none_before_update(self):
        status = FirmwareStatus()
        assert status.band_mode is None


class TestStatusBooleanRobustness:
    def test_g_treats_nonzero_as_enabled(self):
        """Non-1 nonzero values should still be truthy."""
        data = [0] * 26
        data[0] = 0x01
        data[13] = 2  # gesture = 2 (not 1)
        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.is_gesture_enabled is True


class TestScrollDirection:
    def test_scroll_direction_property(self):
        data = [0] * 18
        data[0] = 0x02
        data[16] = 1
        status = FirmwareStatus()
        status.update(bytes(data))
        assert status.scroll_direction == 1

    def test_scroll_direction_in_dict(self):
        status = FirmwareStatus()
        d = status.to_dict()
        assert "scroll_direction" in d
