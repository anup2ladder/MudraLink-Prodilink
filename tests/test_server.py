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
