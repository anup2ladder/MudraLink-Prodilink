"""Tests for prodilink.server - WebSocket bridge."""
import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from prodilink.server import ProdiServer


class TestServerInit:
    def test_default_config(self):
        server = ProdiServer()
        assert server.host == "localhost"
        assert server.port == 8765
        assert server.device is None
        assert server.clients == set()

    def test_custom_config(self):
        server = ProdiServer(host="0.0.0.0", port=9000)
        assert server.host == "0.0.0.0"
        assert server.port == 9000


class TestMessageParsing:
    def test_parse_valid_json(self):
        server = ProdiServer()
        msg = server._parse_message('{"type": "connect"}')
        assert msg == {"type": "connect"}

    def test_parse_invalid_json(self):
        server = ProdiServer()
        msg = server._parse_message("not json")
        assert msg is None

    def test_parse_missing_type(self):
        server = ProdiServer()
        msg = server._parse_message('{"foo": "bar"}')
        assert msg is None


class TestBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_to_multiple_clients(self):
        server = ProdiServer()
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        server.clients = {ws1, ws2}
        await server.broadcast({"type": "test", "value": 42})
        ws1.send.assert_called_once()
        ws2.send.assert_called_once()
        sent = json.loads(ws1.send.call_args[0][0])
        assert sent["type"] == "test"

    @pytest.mark.asyncio
    async def test_broadcast_removes_closed_clients(self):
        server = ProdiServer()
        ws_good = AsyncMock()
        ws_bad = AsyncMock()
        ws_bad.send.side_effect = Exception("closed")
        server.clients = {ws_good, ws_bad}
        await server.broadcast({"type": "test"})
        assert ws_bad not in server.clients


class TestFeatureStateCallback:
    def test_no_auto_reenable(self):
        """Server should NOT auto-re-enable features when they're disabled."""
        server = ProdiServer()
        # Verify no _reenable_task attribute or it's removed
        assert not hasattr(server, '_reenable_task') or server._reenable_task is None


class TestFeatureMapping:
    def test_feature_names_map(self):
        server = ProdiServer()
        assert "gestures" in server.FEATURE_MAP
        assert "pressure" in server.FEATURE_MAP
        assert "navigation" in server.FEATURE_MAP
        assert "snc" in server.FEATURE_MAP
        assert "imu_gyro" in server.FEATURE_MAP
        assert "imu_acc" in server.FEATURE_MAP
        assert "imu_quaternion" in server.FEATURE_MAP
        assert "air_touch" in server.FEATURE_MAP


class TestCommandHandlers:
    """Test _handle_command dispatch for all command types."""

    @pytest.mark.asyncio
    async def test_scan_command(self):
        server = ProdiServer()
        with patch("prodilink.server.BleConnection") as MockBle:
            mock_device = MagicMock()
            mock_device.name = "Mudra Test"
            mock_device.address = "AA:BB:CC:DD:EE:FF"
            MockBle.discover = AsyncMock(return_value=[mock_device])
            result = await server._handle_command({"type": "scan"})
            assert result["type"] == "scan_results"
            assert len(result["devices"]) == 1
            assert result["devices"][0]["name"] == "Mudra Test"

    @pytest.mark.asyncio
    async def test_disconnect_when_not_connected(self):
        server = ProdiServer()
        result = await server._handle_command({"type": "disconnect"})
        assert result["type"] == "disconnected"

    @pytest.mark.asyncio
    async def test_enable_requires_connection(self):
        server = ProdiServer()
        result = await server._handle_command({"type": "enable", "feature": "gestures"})
        assert result["type"] == "error"
        assert "Not connected" in result["message"]

    @pytest.mark.asyncio
    async def test_enable_unknown_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "enable", "feature": "nonexistent"})
        assert result["type"] == "error"
        assert "Unknown feature" in result["message"]

    @pytest.mark.asyncio
    async def test_enable_valid_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.enable_gestures = AsyncMock()
        result = await server._handle_command({"type": "enable", "feature": "gestures"})
        assert result["type"] == "ok"
        server.device.enable_gestures.assert_called_once()

    @pytest.mark.asyncio
    async def test_disable_valid_feature(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.disable_pressure = AsyncMock()
        result = await server._handle_command({"type": "disable", "feature": "pressure"})
        assert result["type"] == "ok"
        server.device.disable_pressure.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_hand(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.set_hand = AsyncMock()
        result = await server._handle_command({"type": "set", "key": "hand", "value": "left"})
        assert result["type"] == "ok"
        server.device.set_hand.assert_called_once_with("left")

    @pytest.mark.asyncio
    async def test_set_unknown_key(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "set", "key": "nonexistent", "value": 1})
        assert result["type"] == "error"
        assert "Unknown setting" in result["message"]

    @pytest.mark.asyncio
    async def test_set_air_mouse_speed(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.set_air_mouse_speed = AsyncMock()
        result = await server._handle_command({"type": "set", "key": "air_mouse_speed", "value": [5, 8]})
        assert result["type"] == "ok"
        server.device.set_air_mouse_speed.assert_called_once_with(5, 8)

    @pytest.mark.asyncio
    async def test_refresh_status(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        server.device.refresh_status = AsyncMock()
        server.device.info_dict = MagicMock(return_value={"name": "test"})
        with patch("prodilink.server.asyncio.sleep", new_callable=AsyncMock):
            result = await server._handle_command({"type": "refresh_status"})
        assert result["type"] == "status"
        server.device.refresh_status.assert_called_once()

    @pytest.mark.asyncio
    async def test_unknown_command(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "totally_fake"})
        assert result["type"] == "error"
        assert "Unknown command" in result["message"]

    @pytest.mark.asyncio
    async def test_get_gesture_config(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({"type": "get_gesture_config"})
        assert result["type"] == "gesture_config"
        assert "config" in result

    @pytest.mark.asyncio
    async def test_set_gesture_binding(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        result = await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": {"action_type": "keystroke", "value": "space"},
        })
        assert result["type"] == "ok"
        assert "TAP" in server.binding_config.bindings

    @pytest.mark.asyncio
    async def test_remove_gesture_binding(self):
        server = ProdiServer()
        server.device = MagicMock()
        server.device.is_connected = True
        # First add a binding
        await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": {"action_type": "keystroke", "value": "space"},
        })
        # Then remove it
        result = await server._handle_command({
            "type": "set_gesture_binding",
            "gesture": "TAP",
            "action": None,
        })
        assert result["type"] == "ok"
        assert "TAP" not in server.binding_config.bindings
