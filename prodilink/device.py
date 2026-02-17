"""High-level MudraLink device interface.

Usage:
    import asyncio
    from prodilink import MudraLink

    async def main():
        device = await MudraLink.discover()
        await device.connect()

        @device.on_gesture
        def handle(gesture):
            print(f"Gesture: {gesture.name}")

        await device.stream()

    asyncio.run(main())
"""
import asyncio
from typing import Callable, Optional

from bleak.backends.device import BLEDevice

from .ble import BleConnection
from .protocol import (
    Characteristic, GestureType,
    parse_command_notification, parse_battery, parse_charging,
    parse_firmware_version, parse_serial_part,
)
from .status import FirmwareStatus
from .commands import CommandBuilder


class MudraLink:
    """Open-source controller for the Mudra Link wristband.

    No proprietary software, no license, no subscription required.
    """

    def __init__(self, ble_device: BLEDevice):
        self._ble_device = ble_device
        self._conn = BleConnection()
        self.status = FirmwareStatus()

        # Device info
        self.battery_level: int = 0
        self.is_charging: bool = False
        self.firmware_version: str = ""
        self.serial_number: int = 0
        self._serial_right: int = 0
        self._serial_left: int = 0

        # Callbacks
        self._on_gesture: Optional[Callable] = None
        self._on_pressure: Optional[Callable] = None
        self._on_button: Optional[Callable] = None
        self._on_nav_delta: Optional[Callable] = None
        self._on_nav_direction: Optional[Callable] = None
        self._on_battery: Optional[Callable] = None
        self._on_charging: Optional[Callable] = None
        self._on_raw_snc: Optional[Callable] = None
        self._on_raw_imu: Optional[Callable] = None
        self._on_disconnect: Optional[Callable] = None

    # --- Discovery ---

    @staticmethod
    async def discover(timeout: float = 10.0) -> "MudraLink":
        """Scan for and return the first Mudra Link device found."""
        devices = await BleConnection.scan(timeout)
        if not devices:
            raise RuntimeError("No Mudra Link devices found")
        return MudraLink(devices[0])

    @staticmethod
    async def discover_all(timeout: float = 10.0) -> list["MudraLink"]:
        """Scan for all Mudra Link devices."""
        devices = await BleConnection.scan(timeout)
        return [MudraLink(d) for d in devices]

    # --- Properties ---

    @property
    def name(self) -> str:
        return self._ble_device.name or "Unknown"

    @property
    def address(self) -> str:
        return self._ble_device.address

    @property
    def is_connected(self) -> bool:
        return self._conn.is_connected

    # --- Connection ---

    async def connect(self):
        """Connect to the device and subscribe to all notifications."""
        await self._conn.connect(self._ble_device)
        self._conn.set_on_disconnect(self._handle_disconnect)

        self._conn.on_notify(Characteristic.COMMAND, self._handle_command)
        self._conn.on_notify(Characteristic.BATTERY, self._handle_battery)
        self._conn.on_notify(Characteristic.CHARGING_STATE, self._handle_charging)
        self._conn.on_notify(Characteristic.SNC, self._handle_snc)
        self._conn.on_notify(Characteristic.IMU, self._handle_imu)

        await self._read_device_info()

    async def disconnect(self):
        """Disconnect from the device."""
        await self._conn.disconnect()

    async def _read_device_info(self):
        """Read battery, firmware version, serial number, charging state."""
        for char, parser, attr in [
            (Characteristic.BATTERY, parse_battery, "battery_level"),
            (Characteristic.CHARGING_STATE, parse_charging, "is_charging"),
            (Characteristic.FIRMWARE_VERSION, parse_firmware_version, "firmware_version"),
        ]:
            try:
                data = await self._conn.read(char)
                setattr(self, attr, parser(data))
            except Exception:
                pass

        for char, side, attr in [
            (Characteristic.SERIAL_RIGHT, "right", "_serial_right"),
            (Characteristic.SERIAL_LEFT, "left", "_serial_left"),
        ]:
            try:
                data = await self._conn.read(char)
                setattr(self, attr, parse_serial_part(data, side))
            except Exception:
                pass

        self.serial_number = self._serial_left + self._serial_right

    # --- Callback registration (decorator style) ---

    def on_gesture(self, func: Callable) -> Callable:
        """Register a gesture callback. Receives GestureType."""
        self._on_gesture = func
        return func

    def on_pressure(self, func: Callable) -> Callable:
        """Register a pressure callback. Receives float 0.0-1.0."""
        self._on_pressure = func
        return func

    def on_button(self, func: Callable) -> Callable:
        """Register a button callback. Receives 'press' or 'release'."""
        self._on_button = func
        return func

    def on_nav_delta(self, func: Callable) -> Callable:
        """Register a navigation delta callback. Receives (dx, dy)."""
        self._on_nav_delta = func
        return func

    def on_nav_direction(self, func: Callable) -> Callable:
        """Register a navigation direction callback. Receives NavigationDirection."""
        self._on_nav_direction = func
        return func

    def on_battery_changed(self, func: Callable) -> Callable:
        """Register a battery level callback. Receives int 0-100."""
        self._on_battery = func
        return func

    def on_charging_changed(self, func: Callable) -> Callable:
        """Register a charging state callback. Receives bool."""
        self._on_charging = func
        return func

    def on_raw_snc(self, func: Callable) -> Callable:
        """Register a raw SNC data callback. Receives bytes."""
        self._on_raw_snc = func
        return func

    def on_raw_imu(self, func: Callable) -> Callable:
        """Register a raw IMU data callback. Receives bytes."""
        self._on_raw_imu = func
        return func

    def on_disconnect(self, func: Callable) -> Callable:
        """Register a disconnect callback."""
        self._on_disconnect = func
        return func

    # --- Feature control ---

    async def enable_gestures(self):
        await self._write_cmd(CommandBuilder.enable_gesture())

    async def disable_gestures(self):
        await self._write_cmd(CommandBuilder.disable_gesture())

    async def enable_pressure(self):
        await self._write_cmd(CommandBuilder.enable_pressure())

    async def disable_pressure(self):
        await self._write_cmd(CommandBuilder.disable_pressure())

    async def enable_navigation(self):
        await self._write_cmd(CommandBuilder.enable_navigation())

    async def disable_navigation(self):
        await self._write_cmd(CommandBuilder.disable_navigation())

    async def enable_snc(self):
        await self._write_cmd(CommandBuilder.enable_snc())

    async def disable_snc(self):
        await self._write_cmd(CommandBuilder.disable_snc())

    async def enable_imu_gyro(self):
        await self._write_cmd(CommandBuilder.enable_imu_gyro())

    async def disable_imu_gyro(self):
        await self._write_cmd(CommandBuilder.disable_imu_gyro())

    async def enable_imu_acc(self):
        await self._write_cmd(CommandBuilder.enable_imu_acc())

    async def disable_imu_acc(self):
        await self._write_cmd(CommandBuilder.disable_imu_acc())

    async def enable_imu_quaternion(self):
        await self._write_cmd(CommandBuilder.enable_imu_quaternion())

    async def disable_imu_quaternion(self):
        await self._write_cmd(CommandBuilder.disable_imu_quaternion())

    async def enable_air_touch(self):
        await self._write_cmd(CommandBuilder.enable_air_touch())

    async def disable_air_touch(self):
        await self._write_cmd(CommandBuilder.disable_air_touch())

    # --- Configuration ---

    async def set_hand(self, hand: str):
        """Set hand type: 'left' or 'right'."""
        h = 0 if hand == "left" else 1
        await self._write_cmd(CommandBuilder.set_hand(h))

    async def set_firmware_target(self, target: str, active: bool):
        """Route data streams. target: 'nav_to_app', 'nav_to_hid', 'gesture_to_hid'."""
        targets = {"nav_to_app": 0, "nav_to_hid": 1, "gesture_to_hid": 2}
        await self._write_cmd(CommandBuilder.set_firmware_target(targets[target], active))

    async def set_air_mouse_speed(self, speed_x: int, speed_y: int):
        await self._write_cmd(CommandBuilder.set_air_mouse_speed(speed_x, speed_y))

    async def set_band_mode(self, mode: str):
        """Set band mode: 'mudra_band' or 'mudra_link'."""
        m = 1 if mode == "mudra_link" else 0
        await self._write_cmd(CommandBuilder.set_band_mode(m))

    async def refresh_status(self):
        """Request fresh status from device."""
        await self._write_cmd(CommandBuilder.get_general_status())
        await self._write_cmd(CommandBuilder.get_airmouse_status())

    # --- Stream ---

    async def stream(self):
        """Block and process events until disconnected or interrupted."""
        while self.is_connected:
            await asyncio.sleep(0.1)

    # --- Internal ---

    async def _write_cmd(self, data: bytes):
        await self._conn.write(Characteristic.COMMAND, data)

    def _handle_command(self, _uuid: str, data: bytearray):
        event_type, payload = parse_command_notification(bytes(data))
        match event_type:
            case "gesture":
                if isinstance(payload, GestureType) and payload == GestureType.TAP:
                    if self._on_button:
                        self._on_button("press")
                if self._on_gesture:
                    self._on_gesture(payload)
            case "button":
                if self._on_button:
                    self._on_button(payload)
            case "pressure":
                if self._on_pressure:
                    self._on_pressure(payload)
            case "navigation_delta":
                if self._on_nav_delta:
                    self._on_nav_delta(*payload)
            case "navigation_direction":
                if self._on_nav_direction:
                    self._on_nav_direction(payload)
            case "general_status" | "airmouse_status":
                self.status.update(bytes(data))

    def _handle_battery(self, _uuid: str, data: bytearray):
        self.battery_level = parse_battery(bytes(data))
        if self._on_battery:
            self._on_battery(self.battery_level)

    def _handle_charging(self, _uuid: str, data: bytearray):
        self.is_charging = parse_charging(bytes(data))
        if self._on_charging:
            self._on_charging(self.is_charging)

    def _handle_snc(self, _uuid: str, data: bytearray):
        if self._on_raw_snc:
            self._on_raw_snc(bytes(data))

    def _handle_imu(self, _uuid: str, data: bytearray):
        if self._on_raw_imu:
            self._on_raw_imu(bytes(data))

    def _handle_disconnect(self):
        if self._on_disconnect:
            self._on_disconnect()
