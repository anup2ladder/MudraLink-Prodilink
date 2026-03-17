"""Firmware status parser for Mudra Link.

Parses the 26+ byte general status and 18+ byte air mouse status
arrays returned by GET_GENERAL_STATUS and GET_AIR_MOUSE_STATUS commands.
"""
from __future__ import annotations

from .protocol import GeneralStatusIndex as GI, AirMouseStatusIndex as AI


class FirmwareStatus:
    """Tracks the device's firmware configuration state.

    Updated by feeding raw notification bytes from status responses.
    """

    def __init__(self):
        self._general: list[int] | None = None
        self._airmouse: list[int] | None = None

    def update(self, data: bytes):
        """Update status from a firmware status notification."""
        d = list(data)
        if not d:
            return
        if d[0] == 0x01:
            self._general = d
        elif d[0] == 0x02:
            self._airmouse = d

    def _g(self, idx: int) -> bool:
        return bool(self._general and len(self._general) > idx and self._general[idx] != 0)

    def _a(self, idx: int) -> int | None:
        if self._airmouse and len(self._airmouse) > idx:
            return self._airmouse[idx]
        return None

    # General status properties
    @property
    def is_snc_enabled(self) -> bool:
        return self._g(GI.SNC)

    @property
    def is_acc_enabled(self) -> bool:
        return self._g(GI.ACC)

    @property
    def is_gyro_enabled(self) -> bool:
        return self._g(GI.GYRO)

    @property
    def is_quaternion_enabled(self) -> bool:
        return self._g(GI.QUATERNION)

    @property
    def is_navigation_enabled(self) -> bool:
        return self._g(GI.NAVIGATION)

    @property
    def is_gesture_enabled(self) -> bool:
        return self._g(GI.GESTURE)

    @property
    def is_pressure_enabled(self) -> bool:
        return self._g(GI.PRESSURE)

    @property
    def is_pinch_pressure_enabled(self) -> bool:
        return self._g(GI.PINCH_PRESSURE)

    @property
    def is_air_touch_enabled(self) -> bool:
        return self._g(GI.AIR_TOUCH)

    # Air mouse status properties
    @property
    def is_nav_to_hid_enabled(self) -> bool:
        return self._a(AI.NAV_TO_HID) == 1

    @property
    def is_nav_to_app_enabled(self) -> bool:
        return self._a(AI.NAV_TO_APP) == 1

    @property
    def is_gesture_to_hid_enabled(self) -> bool:
        return self._a(AI.GESTURE_TO_HID) == 1

    @property
    def mapper_mode(self) -> str | None:
        v = self._a(AI.MAPPER_MODE)
        if v is None:
            return None
        return "keyboard" if v == 1 else "mouse"

    @property
    def hand(self) -> str | None:
        v = self._a(AI.HAND)
        if v is None:
            return None
        return "left" if v == 1 else "right"

    @property
    def band_mode(self) -> str | None:
        v = self._a(AI.BAND_MODE)
        if v is None:
            return None
        return "mudra_link" if v == 1 else "mudra_band"

    @property
    def pointer_speed(self) -> tuple[int, int]:
        return (self._a(AI.POINTER_SPEED_X) or 0, self._a(AI.POINTER_SPEED_Y) or 0)

    @property
    def scroll_speed(self) -> int | None:
        return self._a(AI.SCROLL_SPEED)

    @property
    def scroll_direction(self) -> int | None:
        return self._a(AI.SCROLL_DIRECTION)

    @property
    def hid_frequency(self) -> int | None:
        return self._a(AI.HID_FREQUENCY)

    def to_dict(self) -> dict:
        """Return all status properties as a JSON-serializable dict."""
        return {
            "is_snc_enabled": self.is_snc_enabled,
            "is_acc_enabled": self.is_acc_enabled,
            "is_gyro_enabled": self.is_gyro_enabled,
            "is_quaternion_enabled": self.is_quaternion_enabled,
            "is_navigation_enabled": self.is_navigation_enabled,
            "is_gesture_enabled": self.is_gesture_enabled,
            "is_pressure_enabled": self.is_pressure_enabled,
            "is_pinch_pressure_enabled": self.is_pinch_pressure_enabled,
            "is_air_touch_enabled": self.is_air_touch_enabled,
            "is_nav_to_hid_enabled": self.is_nav_to_hid_enabled,
            "is_nav_to_app_enabled": self.is_nav_to_app_enabled,
            "is_gesture_to_hid_enabled": self.is_gesture_to_hid_enabled,
            "mapper_mode": self.mapper_mode,
            "hand": self.hand,
            "band_mode": self.band_mode,
            "pointer_speed": list(self.pointer_speed),
            "scroll_speed": self.scroll_speed,
            "scroll_direction": self.scroll_direction,
            "hid_frequency": self.hid_frequency,
        }
