"""Tests for prodilink.cli - command-line interface."""
from __future__ import annotations

import asyncio
import argparse
import sys
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_device(**overrides):
    device = AsyncMock()
    device.name = overrides.get("name", "Mudra Link Test")
    device.address = overrides.get("address", "AA:BB:CC:DD:EE:FF")
    device.firmware_version = overrides.get("firmware_version", "1.2.3")
    device.serial_number = overrides.get("serial_number", 12345)
    device.battery_level = overrides.get("battery_level", 85)
    device.is_charging = overrides.get("is_charging", False)

    status = MagicMock()
    status.hand = "right"
    status.band_mode = "mudra_link"
    status.mapper_mode = "mouse"
    status.is_gesture_enabled = True
    status.is_snc_enabled = True
    status.is_navigation_enabled = False
    status.is_gesture_to_hid_enabled = False
    status.is_nav_to_hid_enabled = False
    status.is_nav_to_app_enabled = False
    status.pointer_speed = (5, 5)
    status.scroll_speed = 3
    status.hid_frequency = 50
    for k, v in overrides.items():
        if hasattr(status, k):
            setattr(status, k, v)
    device.status = status

    return device


def _make_ble_device(name="Mudra Link A", address="11:22:33:44:55:66"):
    d = MagicMock()
    d.name = name
    d.address = address
    return d


# ---------------------------------------------------------------------------
# TestScanCommand
# ---------------------------------------------------------------------------

class TestScanCommand:
    @pytest.mark.asyncio
    async def test_scan_finds_devices(self, capsys):
        from prodilink.cli import _cmd_scan
        args = argparse.Namespace(timeout=5.0)
        devs = [_make_ble_device("Mudra A", "11:22:33:44:55:66"),
                _make_ble_device("Mudra B", "AA:BB:CC:DD:EE:FF")]
        with patch("prodilink.ble.BleConnection.discover", new_callable=AsyncMock, return_value=devs) as mock_disc:
            await _cmd_scan(args)
            mock_disc.assert_awaited_once_with(5.0)
        out = capsys.readouterr().out
        assert "Mudra A" in out
        assert "Mudra B" in out
        assert "2 device(s) found" in out

    @pytest.mark.asyncio
    async def test_scan_no_devices(self, capsys):
        from prodilink.cli import _cmd_scan
        args = argparse.Namespace(timeout=10.0)
        with patch("prodilink.ble.BleConnection.discover", new_callable=AsyncMock, return_value=[]):
            await _cmd_scan(args)
        out = capsys.readouterr().out
        assert "No Mudra devices found" in out


# ---------------------------------------------------------------------------
# TestInfoCommand
# ---------------------------------------------------------------------------

class TestInfoCommand:
    @pytest.mark.asyncio
    async def test_info_prints_all_fields(self, capsys):
        from prodilink.cli import _cmd_info
        device = _make_mock_device()
        args = argparse.Namespace(address=None)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_info(args)
        out = capsys.readouterr().out
        assert "Mudra Link Test" in out
        assert "AA:BB:CC:DD:EE:FF" in out
        assert "1.2.3" in out
        assert "12345" in out
        assert "85%" in out
        assert "False" in out
        assert "right" in out
        assert "mudra_link" in out
        assert "mouse" in out
        device.connect.assert_awaited_once()
        device.refresh_status.assert_awaited_once()
        device.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_info_with_address(self):
        from prodilink.cli import _cmd_info
        device = _make_mock_device()
        args = argparse.Namespace(address="AA:BB:CC:DD:EE:FF")
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device) as mock_get, \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_info(args)
        mock_get.assert_awaited_once_with("AA:BB:CC:DD:EE:FF")


# ---------------------------------------------------------------------------
# TestGesturesCommand
# ---------------------------------------------------------------------------

class TestGesturesCommand:
    @pytest.mark.asyncio
    async def test_gestures_enables_snc_and_gestures(self, capsys):
        from prodilink.cli import _cmd_gestures
        device = _make_mock_device()
        device.stream = AsyncMock(side_effect=asyncio.CancelledError)
        args = argparse.Namespace(directional=False, address=None)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_gestures(args)
        device.enable_snc.assert_awaited_once()
        device.enable_gestures.assert_awaited_once()
        device.disable_gestures.assert_awaited_once()
        device.disable_snc.assert_awaited_once()
        device.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_gestures_directional(self, capsys):
        from prodilink.cli import _cmd_gestures
        device = _make_mock_device()
        device.stream = AsyncMock(side_effect=asyncio.CancelledError)
        args = argparse.Namespace(directional=True, address=None)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_gestures(args)
        device.enable_directional_pinch.assert_awaited_once()
        device.disable_directional_pinch.assert_awaited_once()
        out = capsys.readouterr().out
        assert "Directional pinch: enabled" in out

    @pytest.mark.asyncio
    async def test_gestures_count_output(self, capsys):
        from prodilink.cli import _cmd_gestures

        device = _make_mock_device()
        captured_cb = {}

        def fake_on_gesture(fn):
            captured_cb["gesture"] = fn
            return fn
        device.on_gesture = fake_on_gesture

        async def fake_stream():
            captured_cb["gesture"](MagicMock(name="TAP"))
            captured_cb["gesture"](MagicMock(name="DOUBLE_TAP"))
            raise asyncio.CancelledError

        device.stream = AsyncMock(side_effect=fake_stream)
        args = argparse.Namespace(directional=False, address=None)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_gestures(args)
        out = capsys.readouterr().out
        assert "2 gesture(s) received" in out


# ---------------------------------------------------------------------------
# TestRebindCommand
# ---------------------------------------------------------------------------

class TestRebindCommand:
    @pytest.mark.asyncio
    async def test_rebind_status(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command=None)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        out = capsys.readouterr().out
        assert "Mudra Link Test" in out
        assert "AA:BB:CC:DD:EE:FF" in out
        assert "1.2.3" in out
        assert "85%" in out
        assert "Mapper Mode" in out

    @pytest.mark.asyncio
    async def test_rebind_enable(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="enable", nav=False)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.enable_gesture_to_hid.assert_awaited_once()
        device.enable_snc.assert_awaited_once()
        device.enable_gestures.assert_awaited_once()
        out = capsys.readouterr().out
        assert "Gesture -> HID: ENABLED" in out

    @pytest.mark.asyncio
    async def test_rebind_enable_with_nav(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="enable", nav=True)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.enable_nav_to_hid.assert_awaited_once()
        device.enable_navigation.assert_awaited_once()
        out = capsys.readouterr().out
        assert "Nav -> HID:     ENABLED" in out

    @pytest.mark.asyncio
    async def test_rebind_disable(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="disable", nav=False)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.disable_gesture_to_hid.assert_awaited_once()
        out = capsys.readouterr().out
        assert "Gesture -> HID: disabled" in out

    @pytest.mark.asyncio
    async def test_rebind_disable_with_nav(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="disable", nav=True)
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.disable_nav_to_hid.assert_awaited_once()
        out = capsys.readouterr().out
        assert "Nav -> HID:     disabled" in out

    @pytest.mark.asyncio
    async def test_rebind_mode_mouse(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="mode", mapper_mode="mouse")
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.set_mapper_mode.assert_awaited_once_with("mouse")
        out = capsys.readouterr().out
        assert "Mapper mode set to: mouse" in out

    @pytest.mark.asyncio
    async def test_rebind_mode_keyboard(self, capsys):
        from prodilink.cli import _cmd_rebind
        device = _make_mock_device()
        args = argparse.Namespace(address=None, rebind_command="mode", mapper_mode="keyboard")
        with patch("prodilink.cli._get_device", new_callable=AsyncMock, return_value=device), \
             patch("asyncio.sleep", new_callable=AsyncMock):
            await _cmd_rebind(args)
        device.set_mapper_mode.assert_awaited_once_with("keyboard")
        out = capsys.readouterr().out
        assert "Mapper mode set to: keyboard" in out


# ---------------------------------------------------------------------------
# TestDispatch
# ---------------------------------------------------------------------------

class TestDispatch:
    def test_no_command_prints_help(self, capsys):
        from prodilink.cli import main
        with patch("sys.argv", ["prodilink"]):
            main()
        out = capsys.readouterr().out
        assert "usage:" in out.lower() or "prodilink" in out.lower()

    def test_version_flag(self, capsys):
        from prodilink.cli import main
        from prodilink import __version__
        with patch("sys.argv", ["prodilink", "--version"]), \
             pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 0
        out = capsys.readouterr().out
        assert __version__ in out

    @pytest.mark.asyncio
    async def test_dispatch_scan(self):
        from prodilink.cli import _dispatch
        args = argparse.Namespace(command="scan", timeout=5.0)
        with patch("prodilink.cli._cmd_scan", new_callable=AsyncMock) as mock_scan:
            await _dispatch(args)
        mock_scan.assert_awaited_once_with(args)

    @pytest.mark.asyncio
    async def test_dispatch_info(self):
        from prodilink.cli import _dispatch
        args = argparse.Namespace(command="info", address=None)
        with patch("prodilink.cli._cmd_info", new_callable=AsyncMock) as mock_info:
            await _dispatch(args)
        mock_info.assert_awaited_once_with(args)

    @pytest.mark.asyncio
    async def test_dispatch_gestures(self):
        from prodilink.cli import _dispatch
        args = argparse.Namespace(command="gestures", directional=False, address=None)
        with patch("prodilink.cli._cmd_gestures", new_callable=AsyncMock) as mock_gest:
            await _dispatch(args)
        mock_gest.assert_awaited_once_with(args)

    @pytest.mark.asyncio
    async def test_dispatch_rebind(self):
        from prodilink.cli import _dispatch
        args = argparse.Namespace(command="rebind", address=None, rebind_command=None)
        with patch("prodilink.cli._cmd_rebind", new_callable=AsyncMock) as mock_rebind:
            await _dispatch(args)
        mock_rebind.assert_awaited_once_with(args)

    @pytest.mark.asyncio
    async def test_dispatch_serve(self):
        from prodilink.cli import _dispatch
        args = argparse.Namespace(command="serve", host="localhost", port=8765)
        with patch("prodilink.cli._cmd_serve", new_callable=AsyncMock) as mock_serve:
            await _dispatch(args)
        mock_serve.assert_awaited_once_with(args)

    def test_keyboard_interrupt_handled(self, capsys):
        from prodilink.cli import main
        with patch("sys.argv", ["prodilink", "scan"]), \
             patch("asyncio.run", side_effect=KeyboardInterrupt):
            main()
        out = capsys.readouterr().out
        assert "Interrupted" in out

    def test_error_exits_nonzero(self):
        from prodilink.cli import main
        with patch("sys.argv", ["prodilink", "scan"]), \
             patch("asyncio.run", side_effect=RuntimeError("boom")), \
             pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 1


# ---------------------------------------------------------------------------
# TestMainEntryPoint
# ---------------------------------------------------------------------------

class TestMainEntryPoint:
    def test_main_module_imports_and_calls_main(self):
        import importlib
        with patch("prodilink.cli.main") as mock_main:
            if "prodilink.__main__" in sys.modules:
                del sys.modules["prodilink.__main__"]
            importlib.import_module("prodilink.__main__")
            mock_main.assert_called_once()


# ---------------------------------------------------------------------------
# TestHexdump
# ---------------------------------------------------------------------------

class TestHexdump:
    def test_basic_hexdump(self):
        from prodilink.cli import _hexdump
        data = bytes(range(32))
        result = _hexdump(data)
        assert "0000" in result
        assert "0010" in result
        assert "00 01 02" in result

    def test_empty_hexdump(self):
        from prodilink.cli import _hexdump
        result = _hexdump(b"")
        assert result == ""

    def test_ascii_display(self):
        from prodilink.cli import _hexdump
        data = b"Hello\x00World"
        result = _hexdump(data)
        assert "Hello" in result
        assert "World" in result
