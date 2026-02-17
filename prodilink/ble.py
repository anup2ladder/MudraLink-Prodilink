"""Low-level BLE connection management for Mudra Link."""
import asyncio
from typing import Callable, Optional

from bleak import BleakScanner, BleakClient
from bleak.backends.device import BLEDevice

from .protocol import Characteristic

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


class BleConnection:
    """Manages BLE connection to a Mudra Link device."""

    def __init__(self):
        self._client: Optional[BleakClient] = None
        self._device: Optional[BLEDevice] = None
        self._handlers: dict[str, NotifyHandler] = {}
        self._on_disconnect: Optional[Callable] = None

    @staticmethod
    async def scan(timeout: float = 10.0) -> list[BLEDevice]:
        """Scan for Mudra devices. Returns list of discovered BLE devices."""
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

    async def connect(self, device: BLEDevice):
        """Connect to a Mudra Link device and subscribe to notifications."""
        self._device = device
        self._client = BleakClient(
            device,
            disconnected_callback=self._handle_disconnect,
        )
        await self._client.connect()

        for char_uuid in NOTIFY_CHARACTERISTICS:
            try:
                await self._client.start_notify(
                    char_uuid,
                    lambda sender, data, uuid=char_uuid: self._dispatch(uuid, data),
                )
            except Exception:
                pass  # Characteristic might not exist on this firmware version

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

    def set_on_disconnect(self, callback: Callable):
        self._on_disconnect = callback

    async def read(self, char_uuid: str) -> bytes:
        """Read a characteristic value."""
        if not self._client:
            raise RuntimeError("Not connected")
        return await self._client.read_gatt_char(char_uuid)

    async def write(self, char_uuid: str, data: bytes):
        """Write to a characteristic."""
        if not self._client:
            raise RuntimeError("Not connected")
        await self._client.write_gatt_char(char_uuid, data)

    def _dispatch(self, char_uuid: str, data: bytearray):
        handler = self._handlers.get(char_uuid)
        if handler:
            handler(char_uuid, data)

    def _handle_disconnect(self, _client):
        if self._on_disconnect:
            self._on_disconnect()
