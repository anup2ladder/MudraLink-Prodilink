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

Context manager usage:
    async with await MudraLink.discover() as device:
        ...
"""
from __future__ import annotations

import asyncio
import logging
from typing import Callable, Optional

from bleak.backends.device import BLEDevice

from .ble import BleConnection
from .classifier import PinchDirectionClassifier, ClassifierConfig
from .exceptions import DeviceNotFoundError, InvalidParameterError
from .protocol import (
    BatteryInformation, Characteristic, GestureType, IMUSample,
    SecondDeviceType,
    parse_command_notification, parse_message_notification,
    parse_battery, parse_charging,
    parse_firmware_version, parse_serial_part, parse_imu_packet,
)
from .status import FirmwareStatus
from .commands import CommandBuilder

logger = logging.getLogger("prodilink.device")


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

        # Classifier
        self._classifier: Optional[PinchDirectionClassifier] = None

        # Mapper data future (for synchronous get-and-wait)
        self._mapper_data_future: Optional[asyncio.Future] = None
        self._mapper_lock = asyncio.Lock()

        self.battery_info: Optional[BatteryInformation] = None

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
        self._on_imu: Optional[Callable] = None
        self._on_raw_command: Optional[Callable] = None
        self._on_mapper_data: Optional[Callable] = None
        self._on_feature_state: Optional[Callable] = None
        self._on_battery_info: Optional[Callable] = None
        self._on_air_mouse_calibration: Optional[Callable] = None
        self._on_secondary_device: Optional[Callable] = None
        self._on_disconnect: Optional[Callable] = None

    # --- Discovery ---

    @staticmethod
    async def discover(timeout: float = 10.0) -> MudraLink:
        devices = await BleConnection.discover(timeout)
        if not devices:
            raise DeviceNotFoundError(
                "No Mudra Link devices found. Make sure the device is powered on. "
                "For bonded devices, check: bluetoothctl devices"
            )
        return MudraLink(devices[0])

    @staticmethod
    async def discover_all(timeout: float = 10.0) -> list[MudraLink]:
        devices = await BleConnection.discover(timeout)
        return [MudraLink(d) for d in devices]

    @staticmethod
    def from_address(address: str, name: str = "Mudra Link") -> MudraLink:
        ble_device = BLEDevice(address=address, name=name, details=None)
        return MudraLink(ble_device)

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

    def info_dict(self) -> dict:
        d = {
            "name": self.name,
            "address": self.address,
            "battery": self.battery_level,
            "is_charging": self.is_charging,
            "firmware_version": self.firmware_version,
            "serial_number": self.serial_number,
            "is_connected": self.is_connected,
            "status": self.status.to_dict(),
        }
        if self.battery_info is not None:
            d["battery_info"] = self.battery_info.to_dict()
        return d

    async def __aenter__(self) -> MudraLink:
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.disconnect()

    # --- Connection ---

    async def connect(self):
        await self._conn.connect(self._ble_device)
        self._conn.set_on_disconnect(self._handle_disconnect)

        self._conn.on_notify(Characteristic.COMMAND, self._handle_command)
        self._conn.on_notify(Characteristic.BATTERY, self._handle_battery)
        self._conn.on_notify(Characteristic.CHARGING_STATE, self._handle_charging)
        self._conn.on_notify(Characteristic.SNC, self._handle_snc)
        self._conn.on_notify(Characteristic.IMU, self._handle_imu)
        self._conn.on_notify(Characteristic.MESSAGE, self._handle_message)

        await self._read_device_info()
        await self.refresh_status()
        await asyncio.sleep(0.3)

    async def disconnect(self):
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
            except Exception as e:
                logger.debug("Failed to read %s: %s", attr, e)

        for char, side, attr in [
            (Characteristic.SERIAL_RIGHT, "right", "_serial_right"),
            (Characteristic.SERIAL_LEFT, "left", "_serial_left"),
        ]:
            try:
                data = await self._conn.read(char)
                setattr(self, attr, parse_serial_part(data, side))
            except Exception as e:
                logger.debug("Failed to read %s: %s", attr, e)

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

    def on_imu(self, func: Callable) -> Callable:
        """Register a parsed IMU callback. Receives IMUSample."""
        self._on_imu = func
        return func

    def on_raw_command(self, func: Callable) -> Callable:
        """Register a raw command callback. Fires for every COMMAND notification before parsing."""
        self._on_raw_command = func
        return func

    def on_mapper_data(self, func: Callable) -> Callable:
        """Register a mapper data callback. Receives full raw 122 bytes (with tag)."""
        self._on_mapper_data = func
        return func

    def on_feature_state(self, func: Callable) -> Callable:
        self._on_feature_state = func
        return func

    def on_battery_info(self, func: Callable) -> Callable:
        self._on_battery_info = func
        return func

    def on_air_mouse_calibration(self, func: Callable) -> Callable:
        self._on_air_mouse_calibration = func
        return func

    def on_secondary_device(self, func: Callable) -> Callable:
        self._on_secondary_device = func
        return func

    def on_disconnect(self, func: Callable) -> Callable:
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

    async def enable_pinch_pressure(self):
        await self._write_cmd(CommandBuilder.enable_pinch_pressure())

    async def disable_pinch_pressure(self):
        await self._write_cmd(CommandBuilder.disable_pinch_pressure())

    async def recenter_imu(self):
        """Recenter IMU orientation."""
        await self._write_cmd(CommandBuilder.recenter_imu())

    async def reset_air_mouse(self):
        """Reset air mouse calibration."""
        await self._write_cmd(CommandBuilder.reset_air_mouse())

    async def enable_directional_pinch(self, config: ClassifierConfig | None = None):
        """Enable directional pinch detection using IMU data.

        Creates an internal classifier and enables accel + gyro IMU streams.
        LEFT_PINCH gestures will be reclassified into directional variants.
        """
        self._classifier = PinchDirectionClassifier(config)
        await self._write_cmd(CommandBuilder.enable_imu_acc())
        await self._write_cmd(CommandBuilder.enable_imu_gyro())

    async def disable_directional_pinch(self):
        """Disable directional pinch detection and IMU streams."""
        self._classifier = None
        await self._write_cmd(CommandBuilder.disable_imu_acc())
        await self._write_cmd(CommandBuilder.disable_imu_gyro())

    # --- Configuration ---

    async def set_hand(self, hand: str):
        if hand not in ("left", "right"):
            raise InvalidParameterError(f"hand must be 'left' or 'right', got {hand!r}")
        h = 0 if hand == "left" else 1
        await self._write_cmd(CommandBuilder.set_hand(h))

    async def set_firmware_target(self, target: str, active: bool):
        targets = {"nav_to_app": 0, "nav_to_hid": 1, "gesture_to_hid": 2}
        if target not in targets:
            raise InvalidParameterError(
                f"target must be one of {list(targets.keys())}, got {target!r}"
            )
        await self._write_cmd(CommandBuilder.set_firmware_target(targets[target], active))

    async def set_air_mouse_speed(self, speed_x: int, speed_y: int):
        if not (0 <= speed_x <= 255 and 0 <= speed_y <= 255):
            raise InvalidParameterError(
                f"speed_x and speed_y must be 0-255, got ({speed_x}, {speed_y})"
            )
        await self._write_cmd(CommandBuilder.set_air_mouse_speed(speed_x, speed_y))

    async def set_band_mode(self, mode: str):
        if mode not in ("mudra_band", "mudra_link"):
            raise InvalidParameterError(f"mode must be 'mudra_band' or 'mudra_link', got {mode!r}")
        m = 1 if mode == "mudra_link" else 0
        await self._write_cmd(CommandBuilder.set_band_mode(m))

    async def refresh_status(self):
        """Request fresh status from device."""
        await self._write_cmd(CommandBuilder.get_general_status())
        await self._write_cmd(CommandBuilder.get_airmouse_status())

    # --- HID Mapper ---

    async def set_mapper_mode(self, mode: str):
        if mode not in ("mouse", "keyboard"):
            raise InvalidParameterError(f"mode must be 'mouse' or 'keyboard', got {mode!r}")
        m = 1 if mode == "keyboard" else 0
        await self._write_cmd(CommandBuilder.set_mapper_mode(m))

    async def enable_gesture_to_hid(self):
        """Enable gesture → HID routing (band sends HID reports for gestures)."""
        await self.set_firmware_target("gesture_to_hid", True)

    async def disable_gesture_to_hid(self):
        """Disable gesture → HID routing."""
        await self.set_firmware_target("gesture_to_hid", False)

    async def enable_nav_to_hid(self):
        """Enable navigation → HID routing (band sends mouse/pointer HID)."""
        await self.set_firmware_target("nav_to_hid", True)

    async def disable_nav_to_hid(self):
        """Disable navigation → HID routing."""
        await self.set_firmware_target("nav_to_hid", False)

    async def get_hid_mapper(self, mode: str = "mouse", timeout: float = 3.0) -> bytes:
        """Read the current HID mapper payload from device.

        Returns the 121-byte mapper payload (without the 0x03 tag byte).
        """
        async with self._mapper_lock:
            loop = asyncio.get_running_loop()
            self._mapper_data_future = loop.create_future()

            if mode == "keyboard":
                await self._write_cmd(CommandBuilder.get_keyboard_hid_mapper())
            else:
                await self._write_cmd(CommandBuilder.get_mouse_hid_mapper())

            try:
                data = await asyncio.wait_for(self._mapper_data_future, timeout)
                return data
            except asyncio.TimeoutError:
                raise TimeoutError(f"No mapper data response within {timeout}s")
            finally:
                self._mapper_data_future = None

    async def set_hid_mapping(self, data: bytes):
        """Write HID mapping data to the device.

        Args:
            data: the mapper payload bytes (121 bytes, without 0x92 0x03 prefix).
                  Use get_hid_mapper() to read the current blob, modify it,
                  then pass it back here.
        """
        if len(data) != 121:
            logger.warning("HID mapper payload is %d bytes (expected 121)", len(data))
        await self._write_cmd(CommandBuilder.update_hid_mapping(data))

    async def set_hid_frequency(self, freq: int):
        if not 0 <= freq <= 255:
            raise InvalidParameterError(f"freq must be 0-255, got {freq}")
        await self._write_cmd(CommandBuilder.set_hid_frequency(freq))

    async def set_scroll_speed(self, speed: int):
        if not 0 <= speed <= 255:
            raise InvalidParameterError(f"speed must be 0-255, got {speed}")
        await self._write_cmd(CommandBuilder.set_scroll_speed(speed))

    async def set_scroll_direction(self, direction: int):
        if direction not in (0x00, 0xFF):
            raise InvalidParameterError(f"direction must be 0x00 (normal) or 0xFF (reverse), got {direction}")
        await self._write_cmd(CommandBuilder.set_scroll_direction(direction))

    # --- Secondary Device Management ---

    async def get_secondary_devices(self):
        await self._write_cmd(CommandBuilder.get_secondary_devices_list())

    async def pair_secondary_device(self, device_type: SecondDeviceType):
        await self._write_cmd(CommandBuilder.pair_secondary_device(int(device_type)))

    async def unpair_secondary_device(self, device_type: SecondDeviceType):
        await self._write_cmd(CommandBuilder.unpair_secondary_device(int(device_type)))

    async def change_secondary_device(self, device_type: SecondDeviceType):
        await self._write_cmd(CommandBuilder.change_secondary_device(int(device_type)))

    # --- Extended Configuration ---

    async def request_battery_info(self):
        await self._write_cmd(CommandBuilder.request_battery_info())

    async def set_sample_type(self, sample_type: str):
        types = {"16bit": 0, "24bit": 1}
        if sample_type not in types:
            raise InvalidParameterError(f"sample_type must be '16bit' or '24bit', got {sample_type!r}")
        await self._write_cmd(CommandBuilder.set_sample_type(types[sample_type]))

    async def set_device_mode(self, mode: int):
        await self._write_cmd(CommandBuilder.set_device_mode(mode))

    async def enter_shipping_mode(self):
        logger.warning("Entering shipping mode — device will enter low-power state")
        await self._write_cmd(CommandBuilder.enter_shipping_mode())

    async def enter_dfu_mode(self):
        logger.warning("Entering DFU mode — device will reboot into Nordic DFU bootloader")
        await self._write_cmd(CommandBuilder.enter_dfu())

    # --- Stream ---

    async def stream(self):
        while self.is_connected:
            await asyncio.sleep(0.1)

    # --- Internal ---

    def _fire_callback(self, callback, *args):
        """Safely invoke a user callback, logging any exceptions."""
        if callback:
            try:
                callback(*args)
            except Exception:
                logger.exception("Error in user callback %s", getattr(callback, '__name__', callback))

    async def _write_cmd(self, data: bytes):
        await self._conn.write(Characteristic.COMMAND, data)

    def _handle_command(self, _uuid: str, data: bytearray):
        self._fire_callback(self._on_raw_command, bytes(data))
        event_type, payload = parse_command_notification(bytes(data))
        logger.debug("CMD [%s] %s", data.hex(), event_type)
        match event_type:
            case "gesture":
                gesture = payload
                if isinstance(gesture, GestureType) and self._classifier:
                    gesture = self._classifier.classify(gesture)
                # TAP gesture also fires on_button("press") for convenience.
                # Users registering both on_gesture and on_button will see TAP twice.
                if isinstance(gesture, GestureType) and gesture == GestureType.TAP:
                    self._fire_callback(self._on_button, "press")
                self._fire_callback(self._on_gesture, gesture)
            case "button":
                self._fire_callback(self._on_button, payload)
            case "pressure":
                self._fire_callback(self._on_pressure, payload)
            case "navigation_delta":
                try:
                    if self._on_nav_delta:
                        self._on_nav_delta(*payload)
                except Exception:
                    logger.exception("Error in user callback %s", getattr(self._on_nav_delta, '__name__', self._on_nav_delta))
            case "navigation_direction":
                self._fire_callback(self._on_nav_direction, payload)
            case "mapper_data":
                if self._mapper_data_future and not self._mapper_data_future.done():
                    # Return payload only (strip 0x03 tag) for programmatic use
                    self._mapper_data_future.set_result(bytes(data[1:]))
                self._fire_callback(self._on_mapper_data, bytes(data))
            case "general_status" | "airmouse_status":
                self.status.update(bytes(data))
            case "feature_state":
                logger.info("Feature state: group=0x%02x sub=0x%02x enabled=%s",
                            payload["group"], payload["sub"], payload["enabled"])
                if self._on_feature_state:
                    try:
                        self._on_feature_state(payload["group"], payload["sub"], payload["enabled"])
                    except Exception:
                        logger.exception("Error in feature_state callback")
            case "firmware_broadcast":
                logger.debug("Firmware broadcast: group=0x%02x data=%s",
                             payload["group"], bytes(payload["data"]).hex())
            case "stop_advertising" | "firmware_crash" | "sample_type_changed" | "band_connected" | "fuel_gauge_reset" | "battery_info_ack":
                logger.debug("System event: %s", event_type)
            case _:
                logger.warning("Unknown notification: %s", data[:8].hex())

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

        if self._classifier or self._on_imu:
            samples = parse_imu_packet(bytes(data))
            for sample in samples:
                if self._classifier:
                    self._classifier.add_sample(sample)
                if self._on_imu:
                    self._on_imu(sample)

    def _handle_message(self, _uuid: str, data: bytearray):
        event_type, payload = parse_message_notification(bytes(data))
        logger.debug("MSG [%s] %s", data.hex(), event_type)
        match event_type:
            case "battery_information":
                if isinstance(payload, BatteryInformation):
                    self.battery_info = payload
                self._fire_callback(self._on_battery_info, payload)
            case "air_mouse_calibration_finished":
                self._fire_callback(self._on_air_mouse_calibration)
            case "secondary_device_paired" | "secondary_device_unpaired" | "secondary_device_changed":
                self._fire_callback(self._on_secondary_device, event_type, payload)
            case "secondary_device_action_failed":
                self._fire_callback(self._on_secondary_device, event_type, payload)
            case "secondary_device_list_init":
                self._fire_callback(self._on_secondary_device, event_type, None)
            case _:
                logger.debug("Unknown message: %s", data[:8].hex())

    def _handle_disconnect(self):
        if self._on_disconnect:
            self._on_disconnect()
