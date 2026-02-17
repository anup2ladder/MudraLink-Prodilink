"""Tests for prodilink.ble - BLE connection layer."""
import pytest
from prodilink.ble import BleConnection, NOTIFY_CHARACTERISTICS, READ_CHARACTERISTICS
from prodilink.protocol import Characteristic


class TestBleConnectionInit:
    def test_creates_instance(self):
        conn = BleConnection()
        assert conn is not None
        assert conn.is_connected is False

    def test_not_connected_by_default(self):
        conn = BleConnection()
        assert conn.is_connected is False

    @pytest.mark.asyncio
    async def test_read_raises_when_not_connected(self):
        conn = BleConnection()
        with pytest.raises(RuntimeError, match="Not connected"):
            await conn.read(Characteristic.BATTERY)

    @pytest.mark.asyncio
    async def test_write_raises_when_not_connected(self):
        conn = BleConnection()
        with pytest.raises(RuntimeError, match="Not connected"):
            await conn.write(Characteristic.COMMAND, b"\x01")


class TestNotifyCharacteristics:
    def test_all_notify_chars_present(self):
        expected = {
            Characteristic.SNC,
            Characteristic.IMU,
            Characteristic.COMMAND,
            Characteristic.LOGGING,
            Characteristic.MESSAGE,
            Characteristic.BATTERY,
            Characteristic.CHARGING_STATE,
        }
        assert set(NOTIFY_CHARACTERISTICS) == expected

    def test_notify_count(self):
        assert len(NOTIFY_CHARACTERISTICS) == 7


class TestReadCharacteristics:
    def test_all_read_chars_present(self):
        expected = {
            Characteristic.BATTERY,
            Characteristic.FIRMWARE_VERSION,
            Characteristic.SERIAL_RIGHT,
            Characteristic.SERIAL_LEFT,
            Characteristic.CHARGING_STATE,
        }
        assert set(READ_CHARACTERISTICS) == expected


class TestNotifyDispatch:
    def test_handler_registration_and_dispatch(self):
        conn = BleConnection()
        received = []

        def handler(uuid, data):
            received.append((uuid, bytes(data)))

        conn.on_notify(Characteristic.COMMAND, handler)
        conn._dispatch(Characteristic.COMMAND, bytearray([0x61, 0x00]))

        assert len(received) == 1
        assert received[0] == (Characteristic.COMMAND, bytes([0x61, 0x00]))

    def test_unregistered_char_ignored(self):
        conn = BleConnection()
        # Should not raise
        conn._dispatch(Characteristic.SNC, bytearray([0x01, 0x02]))

    def test_disconnect_callback(self):
        conn = BleConnection()
        called = []
        conn.set_on_disconnect(lambda: called.append(True))
        conn._handle_disconnect(None)
        assert called == [True]
