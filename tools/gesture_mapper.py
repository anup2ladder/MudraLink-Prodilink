"""Prodilink Gesture Mapper - bind Mudra gestures to keyboard/mouse actions.

Usage:
    python gesture_mapper.py                    # run with default config
    python gesture_mapper.py config.json        # run with custom config
    python gesture_mapper.py --generate-config  # print default config

Requires: ydotoold running (for Wayland input simulation)
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from prodilink import MudraLink, GestureType, NavigationDirection

# ydotool key codes (Linux input event codes)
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

DEFAULT_CONFIG = {
    "device_name": "mudra",
    "hand": "right",
    "directional_pinch": True,
    "bindings": {
        "TAP": {"action": "key", "keys": ["space"]},
        "DOUBLE_TAP": {"action": "key", "keys": ["enter"]},
        "TWIST": {"action": "key", "keys": ["escape"]},
        "LEFT_PINCH": {"action": "key", "keys": ["left"]},
        "RIGHT_PINCH": {"action": "key", "keys": ["right"]},
        "UP_PINCH": {"action": "key", "keys": ["up"]},
        "DOWN_PINCH": {"action": "key", "keys": ["down"]},
        "DOUBLE_TWIST": {"action": "key", "keys": ["leftalt", "tab"]},
        "PINCH_ROLL_LEFT": {"action": "key", "keys": ["volumedown"]},
        "PINCH_ROLL_RIGHT": {"action": "key", "keys": ["volumeup"]},
    },
    "navigation": {
        "enabled": False,
        "LEFT": {"action": "key", "keys": ["left"]},
        "RIGHT": {"action": "key", "keys": ["right"]},
        "UP": {"action": "key", "keys": ["up"]},
        "DOWN": {"action": "key", "keys": ["down"]},
    },
}


def execute_action(action_config: dict, gesture_name: str):
    """Execute a bound action via ydotool."""
    action = action_config.get("action", "key")

    if action == "key":
        keys = action_config.get("keys", [])
        if not keys:
            return
        codes = []
        for k in keys:
            code = KEY_CODES.get(k.lower())
            if code:
                codes.append(f"{code}:1")
        for k in reversed(keys):
            code = KEY_CODES.get(k.lower())
            if code:
                codes.append(f"{code}:0")
        if codes:
            try:
                subprocess.run(["ydotool", "key"] + codes,
                               capture_output=True, timeout=2)
            except Exception as e:
                print(f"  [!] ydotool error: {e}")

    elif action == "click":
        button = action_config.get("button", "left")
        btn_code = {"left": "0xC0", "right": "0xC1", "middle": "0xC2"}.get(button, "0xC0")
        try:
            subprocess.run(["ydotool", "click", btn_code],
                           capture_output=True, timeout=2)
        except Exception as e:
            print(f"  [!] ydotool error: {e}")

    elif action == "type":
        text = action_config.get("text", "")
        if text:
            try:
                subprocess.run(["ydotool", "type", "--", text],
                               capture_output=True, timeout=2)
            except Exception as e:
                print(f"  [!] ydotool error: {e}")

    elif action == "exec":
        cmd = action_config.get("command", "")
        if cmd:
            try:
                subprocess.Popen(cmd, shell=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as e:
                print(f"  [!] exec error: {e}")


async def main(config_path: str | None = None):
    import warnings
    warnings.warn(
        "gesture_mapper.py is deprecated. Use 'prodilink serve' for the web UI "
        "with integrated gesture binding execution.",
        DeprecationWarning,
        stacklevel=2,
    )
    # Handle args only if called standalone (no explicit config_path)
    if config_path is None and len(sys.argv) > 1:
        if sys.argv[1] == "--generate-config":
            print(json.dumps(DEFAULT_CONFIG, indent=2))
            return
        config_path = sys.argv[1]

    # Load config
    if config_path and Path(config_path).exists():
        with open(config_path) as f:
            config = json.load(f)
        print(f"Loaded config: {config_path}")
    else:
        config = DEFAULT_CONFIG
        print("Using default config")

    bindings = config.get("bindings", {})
    nav_bindings = config.get("navigation", {})
    nav_enabled = nav_bindings.get("enabled", False)
    hand = config.get("hand", "right")
    directional = config.get("directional_pinch", True)

    print(f"\nBindings:")
    for gesture, action in bindings.items():
        keys = action.get("keys", action.get("command", action.get("text", "?")))
        print(f"  {gesture:20s} -> {action['action']}: {keys}")
    if nav_enabled:
        print(f"\nNavigation: enabled")
    if directional:
        print(f"Directional pinch: enabled")
    print()

    # Discover and connect
    print("Searching for Mudra device...")
    device = await MudraLink.discover()
    print(f"Connecting to {device.name} ({device.address})...")
    await device.connect()
    print(f"Connected! FW: {device.firmware_version}  Battery: {device.battery_level}%")

    # Configure
    await device.set_hand(hand)
    await device.enable_snc()
    await asyncio.sleep(0.3)
    await device.enable_gestures()
    await asyncio.sleep(0.3)

    if directional:
        await device.enable_directional_pinch()
        await asyncio.sleep(0.3)

    if nav_enabled:
        await device.enable_navigation()
        await asyncio.sleep(0.3)

    gesture_count = 0

    @device.on_gesture
    def on_gesture(gesture):
        nonlocal gesture_count
        name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
        if name in bindings:
            gesture_count += 1
            action = bindings[name]
            keys = action.get("keys", action.get("command", action.get("text", "")))
            print(f"  [{gesture_count:4d}] {name:20s} -> {keys}")
            execute_action(action, name)
        else:
            gesture_count += 1
            print(f"  [{gesture_count:4d}] {name:20s}    (no binding)")

    if nav_enabled:
        @device.on_nav_direction
        def on_nav(direction):
            name = direction.name if isinstance(direction, NavigationDirection) else str(direction)
            if name in nav_bindings:
                action = nav_bindings[name]
                if isinstance(action, dict):
                    execute_action(action, f"NAV_{name}")

    print(f"\n{'=' * 50}")
    print(f"  PRODILINK GESTURE MAPPER ACTIVE")
    print(f"  Press Ctrl+C to stop")
    print(f"{'=' * 50}\n")

    try:
        await device.stream()
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n\nShutting down...")

    # Cleanup
    await device.disable_gestures()
    await device.disable_snc()
    if directional:
        await device.disable_directional_pinch()
    if nav_enabled:
        await device.disable_navigation()
    await device.disconnect()

    print(f"Total gestures: {gesture_count}")
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
