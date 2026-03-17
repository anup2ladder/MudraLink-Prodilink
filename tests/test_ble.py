"""Tests for prodilink.ble - BLE connection layer."""
import asyncio
import os
from unittest.mock import AsyncMock, MagicMock, PropertyMock
import pytest
from prodilink.ble import BleConnection, NOTIFY_CHARACTERISTICS, READ_CHARACTERISTICS, _ensure_dbus, DBUS_SOCKET
from prodilink.exceptions import NotConnectedError, ConnectionTimeoutError
from prodilink.protocol import Characteristic, ConnectionState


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
        with pytest.raises(NotConnectedError, match="Not connected"):
            await conn.read(Characteristic.BATTERY)

    @pytest.mark.asyncio
    async def test_write_raises_when_not_connected(self):
        conn = BleConnection()
        with pytest.raises(NotConnectedError, match="Not connected"):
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


class TestEnsureDbus:
    def test_sets_env_when_socket_exists(self, monkeypatch, tmp_path):
        sock = tmp_path / "system_bus_socket"
        sock.touch()
        monkeypatch.setattr("prodilink.ble.DBUS_SOCKET", str(sock))
        monkeypatch.delenv("DBUS_SYSTEM_BUS_ADDRESS", raising=False)
        _ensure_dbus()
        assert os.environ["DBUS_SYSTEM_BUS_ADDRESS"] == f"unix:path={sock}"

    def test_no_overwrite_existing_env(self, monkeypatch, tmp_path):
        sock = tmp_path / "system_bus_socket"
        sock.touch()
        monkeypatch.setattr("prodilink.ble.DBUS_SOCKET", str(sock))
        monkeypatch.setenv("DBUS_SYSTEM_BUS_ADDRESS", "custom:value")
        _ensure_dbus()
        assert os.environ["DBUS_SYSTEM_BUS_ADDRESS"] == "custom:value"

    def test_no_set_when_socket_missing(self, monkeypatch):
        monkeypatch.setattr("prodilink.ble.DBUS_SOCKET", "/nonexistent/socket")
        monkeypatch.delenv("DBUS_SYSTEM_BUS_ADDRESS", raising=False)
        _ensure_dbus()
        assert "DBUS_SYSTEM_BUS_ADDRESS" not in os.environ


class TestFromAddress:
    def test_from_address_creates_device(self):
        from prodilink.device import MudraLink
        d = MudraLink.from_address("AA:BB:CC:DD:EE:FF")
        assert d.address == "AA:BB:CC:DD:EE:FF"
        assert d.name == "Mudra Link"

    def test_from_address_custom_name(self):
        from prodilink.device import MudraLink
        d = MudraLink.from_address("11:22:33:44:55:66", name="My Band")
        assert d.name == "My Band"


class TestPostConnectDelay:
    def test_default_delay(self):
        conn = BleConnection()
        assert conn.post_connect_delay == 2.0

    def test_custom_delay(self):
        conn = BleConnection(post_connect_delay=0.5)
        assert conn.post_connect_delay == 0.5


class TestReconnectConfig:
    def test_default_reconnect_enabled(self):
        conn = BleConnection()
        assert conn.max_reconnect_attempts == 3
        assert conn.reconnect_delay == 3.0

    def test_set_reconnect(self):
        conn = BleConnection(max_reconnect_attempts=5, reconnect_delay=1.0)
        assert conn.max_reconnect_attempts == 5
        assert conn.reconnect_delay == 1.0

    def test_disable_reconnect(self):
        conn = BleConnection(max_reconnect_attempts=0)
        assert conn.max_reconnect_attempts == 0


class TestDispatchErrorHandling:
    def test_exception_in_handler_does_not_propagate(self):
        conn = BleConnection()

        def bad_handler(uuid, data):
            raise ValueError("callback bug")

        conn.on_notify("test-uuid", bad_handler)
        # Should not raise
        conn._dispatch("test-uuid", bytearray([0x01]))

    def test_handler_called_after_error(self):
        conn = BleConnection()
        calls = []

        def flaky_handler(uuid, data):
            calls.append(data)
            if len(calls) == 1:
                raise RuntimeError("first call fails")

        conn.on_notify("test-uuid", flaky_handler)
        conn._dispatch("test-uuid", bytearray([0x01]))
        conn._dispatch("test-uuid", bytearray([0x02]))
        assert len(calls) == 2


class TestReadWriteTimeout:
    @pytest.mark.asyncio
    async def test_read_timeout(self):
        conn = BleConnection()
        mock_client = MagicMock()

        async def slow_read(_char_uuid):
            await asyncio.sleep(10)

        mock_client.read_gatt_char = AsyncMock(side_effect=slow_read)
        type(mock_client).is_connected = PropertyMock(return_value=True)
        conn._client = mock_client

        with pytest.raises(ConnectionTimeoutError, match="Read timed out"):
            await conn.read(Characteristic.BATTERY, timeout=0.01)

    @pytest.mark.asyncio
    async def test_write_timeout(self):
        conn = BleConnection()
        mock_client = MagicMock()

        async def slow_write(_char_uuid, _data):
            await asyncio.sleep(10)

        mock_client.write_gatt_char = AsyncMock(side_effect=slow_write)
        type(mock_client).is_connected = PropertyMock(return_value=True)
        conn._client = mock_client

        with pytest.raises(ConnectionTimeoutError, match="Write timed out"):
            await conn.write(Characteristic.COMMAND, b"\x01", timeout=0.01)


class TestConnectionState:
    def test_disconnected_by_default(self):
        conn = BleConnection()
        assert conn.connection_state == ConnectionState.DISCONNECTED

    def test_connected_state(self):
        conn = BleConnection()
        mock_client = MagicMock()
        type(mock_client).is_connected = PropertyMock(return_value=True)
        conn._client = mock_client
        assert conn.connection_state == ConnectionState.CONNECTED

    def test_connecting_state(self):
        conn = BleConnection()
        conn._reconnecting = True
        assert conn.connection_state == ConnectionState.CONNECTING

    def test_reconnecting_takes_priority(self):
        conn = BleConnection()
        mock_client = MagicMock()
        type(mock_client).is_connected = PropertyMock(return_value=True)
        conn._client = mock_client
        conn._reconnecting = True
        assert conn.connection_state == ConnectionState.CONNECTING
