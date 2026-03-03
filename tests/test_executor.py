"""Tests for prodilink.executor - gesture binding runtime execution."""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from prodilink.bindings import GestureBinding, BindingConfig
from prodilink.executor import BindingExecutor
from prodilink.protocol import GestureType


class TestBindingExecutor:
    def _make_executor(self, bindings_dict, device=None):
        bindings = {
            name: GestureBinding(
                gesture=name,
                action_type=b["action_type"],
                value=b["value"],
            )
            for name, b in bindings_dict.items()
        }
        config = BindingConfig(bindings=bindings)
        return BindingExecutor(config, device=device)

    @pytest.mark.asyncio
    async def test_no_binding_does_nothing(self):
        executor = self._make_executor({})
        await executor.execute(GestureType.TAP)

    @pytest.mark.asyncio
    async def test_none_action_does_nothing(self):
        executor = self._make_executor({
            "TAP": {"action_type": "none", "value": ""},
        })
        await executor.execute(GestureType.TAP)

    @pytest.mark.asyncio
    @patch("prodilink.executor.asyncio.create_subprocess_exec")
    async def test_keystroke_calls_ydotool(self, mock_subprocess):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b""))
        mock_proc.returncode = 0
        mock_subprocess.return_value = mock_proc

        executor = self._make_executor({
            "TAP": {"action_type": "keystroke", "value": "space"},
        })
        await executor.execute(GestureType.TAP)
        mock_subprocess.assert_called_once()
        args = mock_subprocess.call_args[0]
        assert args[0] == "ydotool"

    @pytest.mark.asyncio
    async def test_hid_key_is_noop(self):
        """HID key bindings are handled by device firmware after sync, not per-gesture."""
        mock_device = AsyncMock()
        executor = self._make_executor(
            {"TAP": {"action_type": "hid_key", "value": "0x04"}},
            device=mock_device,
        )
        await executor.execute(GestureType.TAP)
        mock_device.set_hid_mapping.assert_not_called()

    @pytest.mark.asyncio
    async def test_hid_key_no_device_does_not_raise(self):
        executor = self._make_executor({
            "TAP": {"action_type": "hid_key", "value": "0x04"},
        })
        await executor.execute(GestureType.TAP)

    @pytest.mark.asyncio
    @patch("prodilink.executor.asyncio.create_subprocess_exec")
    async def test_command_runs_shell(self, mock_subprocess):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b""))
        mock_proc.returncode = 0
        mock_subprocess.return_value = mock_proc

        executor = self._make_executor({
            "TAP": {"action_type": "command", "value": "echo hello"},
        })
        await executor.execute(GestureType.TAP)
        mock_subprocess.assert_called_once()
        args = mock_subprocess.call_args[0]
        assert args[0] == "sh"
        assert args[1] == "-c"
        assert args[2] == "echo hello"

    def test_update_config(self):
        executor = self._make_executor({})
        new_config = BindingConfig(bindings={
            "TAP": GestureBinding("TAP", "keystroke", "enter"),
        })
        executor.update_config(new_config)
        assert "TAP" in executor._config.bindings

    def test_set_device(self):
        executor = self._make_executor({})
        assert executor._device is None
        mock_device = AsyncMock()
        executor.set_device(mock_device)
        assert executor._device is mock_device

    @pytest.mark.asyncio
    @patch("prodilink.executor.asyncio.create_subprocess_exec")
    async def test_keystroke_multi_key_sends_press_and_release(self, mock_subprocess):
        mock_proc = AsyncMock()
        mock_proc.communicate = AsyncMock(return_value=(b"", b""))
        mock_proc.returncode = 0
        mock_subprocess.return_value = mock_proc

        executor = self._make_executor({
            "TAP": {"action_type": "keystroke", "value": "leftctrl a"},
        })
        await executor.execute(GestureType.TAP)
        mock_subprocess.assert_called_once()
        args = mock_subprocess.call_args[0]
        # Should have press codes for leftctrl and a, then release in reverse
        assert args[0] == "ydotool"
        assert args[1] == "key"
        # leftctrl=29, a=30: press both then release in reverse
        assert "29:1" in args
        assert "30:1" in args
        assert "30:0" in args
        assert "29:0" in args

    @pytest.mark.asyncio
    @patch("prodilink.executor.asyncio.create_subprocess_exec")
    async def test_keystroke_invalid_key_skips(self, mock_subprocess):
        executor = self._make_executor({
            "TAP": {"action_type": "keystroke", "value": "nonexistent_key"},
        })
        await executor.execute(GestureType.TAP)
        mock_subprocess.assert_not_called()

    @pytest.mark.asyncio
    async def test_hid_key_decimal_value_is_noop(self):
        """HID key with decimal value is also a no-op (device handles after sync)."""
        mock_device = AsyncMock()
        executor = self._make_executor(
            {"TAP": {"action_type": "hid_key", "value": "4"}},
            device=mock_device,
        )
        await executor.execute(GestureType.TAP)
        mock_device.set_hid_mapping.assert_not_called()
