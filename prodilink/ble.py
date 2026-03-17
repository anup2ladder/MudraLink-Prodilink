"""Low-level BLE connection management for Mudra Link."""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Callable, Optional

from bleak import BleakScanner, BleakClient
from bleak.backends.device import BLEDevice

from .exceptions import NotConnectedError, ConnectionError as ProdiConnectionError, ConnectionTimeoutError
from .protocol import Characteristic, ConnectionState

logger = logging.getLogger("prodilink.ble")

NOTIFY_CHARACTERISTICS = [
    Characteristic.SNC,
    Characteristic.IMU,
    Characteristic.COMMAND,
    Characteristic.LOGGING,
    Characteristic.MESSAGE,
    Characteristic.BATTERY,
    Characteristic.CHARGING_STATE,
]

READ_CHARACTERISTICS = [
    Characteristic.BATTERY,
    Characteristic.FIRMWARE_VERSION,
    Characteristic.SERIAL_RIGHT,
    Characteristic.SERIAL_LEFT,
    Characteristic.CHARGING_STATE,
]

NotifyHandler = Callable[[str, bytearray], None]

DBUS_SOCKET = "/run/dbus/system_bus_socket"


def _ensure_dbus():
    """Set DBUS_SYSTEM_BUS_ADDRESS if the system socket exists."""
    if os.path.exists(DBUS_SOCKET):
        os.environ.setdefault(
            "DBUS_SYSTEM_BUS_ADDRESS",
            f"unix:path={DBUS_SOCKET}",
        )


class BleConnection:
    """Manages BLE connection to a Mudra Link device."""

    def __init__(self, max_reconnect_attempts: int = 3, reconnect_delay: float = 3.0,
                 post_connect_delay: float = 2.0):
        self._client: Optional[BleakClient] = None
        self._device: Optional[BLEDevice] = None
        self._handlers: dict[str, NotifyHandler] = {}
        self._on_disconnect: Optional[Callable[[], None]] = None
        self.max_reconnect_attempts = max_reconnect_attempts
        self.reconnect_delay = reconnect_delay
        self.post_connect_delay = post_connect_delay
        self._reconnecting = False
        self._loop: asyncio.AbstractEventLoop | None = None

    @staticmethod
    async def find_bonded(name_filter: str = "mudra") -> list[BLEDevice]:
        """Find bonded Mudra devices in BlueZ D-Bus without scanning.

        Bonded devices use random BLE addresses that change, so they can't be
        found by scanning. Instead, look them up directly in the BlueZ D-Bus
        object manager.
        """
        _ensure_dbus()
        try:
            from bleak.backends.bluezdbus.manager import get_global_bluez_manager
        except ImportError:
            return []

        manager = await get_global_bluez_manager()
        devices: list[BLEDevice] = []

        for path, all_props in manager._properties.items():
            if "org.bluez.Device1" not in all_props:
                continue
            props = all_props["org.bluez.Device1"]
            name = props.get("Name", "")
            if name and name_filter.lower() in name.lower():
                devices.append(BLEDevice(
                    address=props.get("Address", ""),
                    name=name,
                    details={"path": path, "props": props},
                    rssi=props.get("RSSI", -50),
                ))

        return devices

    @staticmethod
    async def scan(timeout: float = 10.0) -> list[BLEDevice]:
        """Scan for Mudra devices. Returns list of discovered BLE devices."""
        _ensure_dbus()
        devices: list[BLEDevice] = []
        seen: set[str] = set()

        def callback(device: BLEDevice, _adv_data):
            if device.name and "mudra" in device.name.lower():
                if device.address not in seen:
                    seen.add(device.address)
                    devices.append(device)

        scanner = BleakScanner(detection_callback=callback)
        await scanner.start()
        await asyncio.sleep(timeout)
        await scanner.stop()
        return devices

    @staticmethod
    async def discover(timeout: float = 10.0) -> list[BLEDevice]:
        """Find Mudra devices: check bonded first, then fall back to scanning."""
        bonded = await BleConnection.find_bonded()
        if bonded:
            return bonded
        return await BleConnection.scan(timeout)

    async def connect(self, device: BLEDevice):
        """Connect to a Mudra Link device and subscribe to notifications."""
        _ensure_dbus()
        self._device = device
        logger.info("Connecting to %s (%s)", device.name, device.address)
        # Use address string when BLEDevice has no D-Bus details (from_address case).
        # BleakClient accepts address strings and resolves the D-Bus path internally.
        target = device if device.details else device.address
        self._client = BleakClient(
            target,
            disconnected_callback=self._handle_disconnect,
        )
        try:
            await self._client.connect()
        except Exception as e:
            logger.error("Connection failed: %s", e)
            self._client = None
            raise ProdiConnectionError(
                f"Failed to connect to {device.name or 'device'} "
                f"({device.address}): {e}\n"
                f"Make sure the device is powered on and in range. "
                f"For bonded devices, try: bluetoothctl connect {device.address}"
            ) from e

        logger.info("BLE connected successfully")

        # Allow device time to initialize (SDK uses 10s, we use configurable default 2s)
        if self.post_connect_delay > 0:
            logger.debug("Post-connect stabilization delay: %.1fs", self.post_connect_delay)
            await asyncio.sleep(self.post_connect_delay)

        self._loop = asyncio.get_running_loop()

        # Subscribe to notifications on each characteristic.
        # Try AcquireNotify first (bleak v2 default), fall back to StartNotify.
        for char_uuid in NOTIFY_CHARACTERISTICS:
            callback = lambda sender, data, uuid=char_uuid: self._dispatch(uuid, data)
            try:
                await self._client.start_notify(char_uuid, callback)
                logger.debug("Subscribed to %s (AcquireNotify)", char_uuid[-4:])
            except Exception as e1:
                logger.debug("AcquireNotify failed for %s: %s", char_uuid[-4:], e1)
                try:
                    await self._client.start_notify(
                        char_uuid, callback,
                        bluez={"use_start_notify": True},
                    )
                    logger.debug("Subscribed to %s (StartNotify)", char_uuid[-4:])
                except Exception as e2:
                    logger.warning(
                        "Failed to subscribe to %s: %s: %s",
                        char_uuid[-4:], type(e2).__name__, e2,
                    )

    async def disconnect(self):
        """Disconnect from the device."""
        if self._client and self._client.is_connected:
            await self._client.disconnect()
        self._client = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    def on_notify(self, char_uuid: str, handler: NotifyHandler):
        """Register a handler for notifications on a characteristic."""
        self._handlers[char_uuid] = handler

    def set_on_disconnect(self, callback: Callable[[], None]):
        self._on_disconnect = callback

    @property
    def connection_state(self) -> ConnectionState:
        if self._reconnecting:
            return ConnectionState.CONNECTING
        if self._client and self._client.is_connected:
            return ConnectionState.CONNECTED
        return ConnectionState.DISCONNECTED

    async def read(self, char_uuid: str, timeout: float = 10.0) -> bytes:
        """Read a characteristic value."""
        if not self._client:
            raise NotConnectedError("Not connected")
        try:
            return bytes(await asyncio.wait_for(self._client.read_gatt_char(char_uuid), timeout))
        except asyncio.TimeoutError:
            raise ConnectionTimeoutError(f"Read timed out after {timeout}s on {char_uuid[-4:]}")

    async def write(self, char_uuid: str, data: bytes, timeout: float = 10.0):
        """Write to a characteristic."""
        if not self._client:
            raise NotConnectedError("Not connected")
        try:
            await asyncio.wait_for(self._client.write_gatt_char(char_uuid, data), timeout)
        except asyncio.TimeoutError:
            raise ConnectionTimeoutError(f"Write timed out after {timeout}s on {char_uuid[-4:]}")

    def _dispatch(self, char_uuid: str, data: bytearray):
        handler = self._handlers.get(char_uuid)
        if handler:
            logger.debug("Notification on %s: %d bytes", char_uuid[-4:], len(data))
            try:
                handler(char_uuid, data)
            except Exception:
                logger.exception("Error in notification handler for %s", char_uuid[-4:])
        else:
            logger.debug("No handler for %s (%d bytes dropped)", char_uuid[-4:], len(data))

    def _handle_disconnect(self, _client):
        logger.info("Device disconnected")
        if self.max_reconnect_attempts > 0 and self._device and not self._reconnecting:
            if self._loop and self._loop.is_running():
                self._loop.call_soon_threadsafe(
                    self._loop.create_task, self._attempt_reconnect()
                )
        elif self._on_disconnect:
            self._on_disconnect()

    async def _attempt_reconnect(self):
        """Try to reconnect to the device."""
        self._reconnecting = True
        for attempt in range(1, self.max_reconnect_attempts + 1):
            logger.info("Reconnect attempt %d/%d", attempt, self.max_reconnect_attempts)
            try:
                await asyncio.sleep(self.reconnect_delay)
                if self._device is not None:
                    await self.connect(self._device)
                logger.info("Reconnected successfully")
                self._reconnecting = False
                return
            except Exception as e:
                logger.warning("Reconnect attempt %d failed: %s", attempt, e)
        logger.error("All reconnect attempts exhausted")
        self._reconnecting = False
        if self._on_disconnect:
            self._on_disconnect()
