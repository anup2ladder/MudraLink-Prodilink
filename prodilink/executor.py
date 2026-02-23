"""Gesture binding executor for Prodilink.

Executes gesture bindings at runtime: keystrokes via ydotool,
HID keys via device firmware, or shell commands.
"""
import asyncio
import logging
from typing import TYPE_CHECKING

from .bindings import BindingConfig
from .protocol import GestureType

if TYPE_CHECKING:
    from .device import MudraLink

logger = logging.getLogger("prodilink.executor")

# ydotool key codes (Linux input event codes).
# Maps human-readable key names to their numeric code strings.
KEY_CODES = {
    "enter": "28", "space": "57", "backspace": "14", "tab": "15",
    "escape": "1", "up": "103", "down": "108", "left": "105", "right": "106",
    "volumeup": "115", "volumedown": "114", "mute": "113",
    "playpause": "164", "nextsong": "163", "previoussong": "165",
    "a": "30", "b": "48", "c": "46", "d": "32", "e": "18", "f": "33",
    "g": "34", "h": "35", "i": "23", "j": "36", "k": "37", "l": "38",
    "m": "50", "n": "49", "o": "24", "p": "25", "q": "16", "r": "19",
    "s": "31", "t": "20", "u": "22", "v": "47", "w": "17", "x": "45",
    "y": "21", "z": "44",
    "1": "2", "2": "3", "3": "4", "4": "5", "5": "6",
    "6": "7", "7": "8", "8": "9", "9": "10", "0": "11",
    "f1": "59", "f2": "60", "f3": "61", "f4": "62", "f5": "63",
    "f6": "64", "f7": "65", "f8": "66", "f9": "67", "f10": "68",
    "f11": "87", "f12": "88",
    "leftctrl": "29", "leftshift": "42", "leftalt": "56", "leftmeta": "125",
    "rightctrl": "97", "rightshift": "54", "rightalt": "100",
}


class BindingExecutor:
    """Executes gesture bindings during a live session.

    Dispatches to the appropriate backend based on action_type:
    - "keystroke": simulates key press/release via ydotool
    - "hid_key": writes HID keycode to device firmware
    - "command": runs a shell command
    - "none": does nothing
    """

    def __init__(self, config: BindingConfig, device: "MudraLink | None" = None):
        self._config = config
        self._device = device

    def update_config(self, config: BindingConfig) -> None:
        """Replace the active binding configuration."""
        self._config = config

    def set_device(self, device: "MudraLink | None") -> None:
        """Set or clear the connected device reference."""
        self._device = device

    async def execute(self, gesture: GestureType) -> None:
        """Execute the binding associated with the given gesture.

        Silently returns if no binding exists or the action type is "none".
        Exceptions from action handlers are logged, not raised.
        """
        name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
        binding = self._config.bindings.get(name)
        if not binding or binding.action_type == "none":
            return

        try:
            match binding.action_type:
                case "keystroke":
                    await self._simulate_key(binding.value)
                case "hid_key":
                    await self._write_hid(binding.value)
                case "command":
                    await self._run_command(binding.value)
        except Exception:
            logger.exception("Error executing binding for %s", name)

    async def _simulate_key(self, keys_str: str) -> None:
        """Simulate key press/release via ydotool.

        Accepts space-separated key names (e.g. "leftctrl a").
        Generates press events in order, then release events in reverse.
        """
        keys = keys_str.split()
        codes = []
        for key in keys:
            code = KEY_CODES.get(key.lower())
            if code:
                codes.append(f"{code}:1")
        for key in reversed(keys):
            code = KEY_CODES.get(key.lower())
            if code:
                codes.append(f"{code}:0")

        if not codes:
            logger.warning("No valid key codes for: %s", keys_str)
            return

        proc = await asyncio.create_subprocess_exec(
            "ydotool", "key", *codes,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode:
            logger.warning("ydotool error: %s", stderr.decode(errors="ignore"))

    async def _write_hid(self, value: str) -> None:
        """Write an HID keycode to the device firmware."""
        if not self._device:
            logger.warning("No device connected, cannot write HID key: %s", value)
            return

        try:
            if value.startswith("0x"):
                hid_byte = int(value, 16)
            else:
                hid_byte = int(value)
            await self._device.set_hid_mapping(bytes([hid_byte]))
        except (ValueError, TypeError) as exc:
            logger.warning("Invalid HID key value %s: %s", value, exc)

    async def _run_command(self, command: str) -> None:
        """Run a shell command via sh -c."""
        proc = await asyncio.create_subprocess_exec(
            "sh", "-c", command,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode:
            logger.warning(
                "Command failed (%s): %s",
                command,
                stderr.decode(errors="ignore"),
            )
