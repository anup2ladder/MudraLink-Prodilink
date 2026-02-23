#!/usr/bin/env python3
"""Prodilink Air Mouse - virtual mouse driven by Mudra Link navigation.

Receives navigation deltas over BLE and emits mouse movement via uinput.
This bypasses the band's built-in HID mouse (which has inverted Y-axis)
and gives you correct pointer movement with configurable sensitivity.

Usage:
    sudo python tools/air_mouse.py                   # default settings
    sudo python tools/air_mouse.py --speed 2.0       # 2x sensitivity
    sudo python tools/air_mouse.py --no-invert-y     # don't invert Y
    sudo python tools/air_mouse.py --gestures         # also enable gestures

Requires: python-evdev (pip install evdev)
Note: uinput needs root or uinput group membership.
"""
import argparse
import asyncio

import evdev
from evdev import UInput, ecodes

from prodilink import MudraLink


def create_virtual_mouse() -> UInput:
    """Create a uinput virtual mouse device."""
    cap = {
        ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y, ecodes.REL_WHEEL],
        ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT, ecodes.BTN_MIDDLE],
    }
    return UInput(cap, name="Prodilink Air Mouse", vendor=0x1234, product=0x5678)


async def main():
    parser = argparse.ArgumentParser(description="Mudra Link air mouse via uinput")
    parser.add_argument("--speed", type=float, default=1.0, help="Pointer speed multiplier")
    parser.add_argument("--no-invert-y", action="store_true", help="Don't invert Y axis")
    parser.add_argument("--address", help="Device BLE address (skip discovery)")
    parser.add_argument("--gestures", action="store_true", help="Also stream gestures to stdout")
    args = parser.parse_args()

    invert_y = not args.no_invert_y
    speed = args.speed

    # Create virtual mouse
    mouse = create_virtual_mouse()
    print(f"Virtual mouse created: {mouse.device.path}")
    print(f"  Speed: {speed}x  Invert Y: {invert_y}")

    # Connect to device
    print("\nSearching for Mudra device...")
    if args.address:
        device = MudraLink.from_address(args.address)
    else:
        device = await MudraLink.discover()

    print(f"Connecting to {device.name} ({device.address})...")
    await device.connect()
    print(f"Connected! FW: {device.firmware_version}  Battery: {device.battery_level}%")

    # Disable band's own HID mouse, use app-routed deltas instead
    await device.set_firmware_target("nav_to_hid", False)
    await asyncio.sleep(0.1)
    await device.set_firmware_target("nav_to_app", True)
    await asyncio.sleep(0.1)

    # Enable SNC + navigation
    await device.enable_snc()
    await asyncio.sleep(0.2)
    await device.enable_navigation()
    await asyncio.sleep(0.2)

    if args.gestures:
        await device.enable_gestures()
        await asyncio.sleep(0.2)

    # Accumulator for sub-pixel movement
    acc_x = 0.0
    acc_y = 0.0

    @device.on_nav_delta
    def on_delta(dx, dy):
        nonlocal acc_x, acc_y
        if invert_y:
            dy = -dy
        acc_x += dx * speed
        acc_y += dy * speed
        # Only emit integer pixels, keep remainder
        ix = int(acc_x)
        iy = int(acc_y)
        if ix or iy:
            acc_x -= ix
            acc_y -= iy
            mouse.write(ecodes.EV_REL, ecodes.REL_X, ix)
            mouse.write(ecodes.EV_REL, ecodes.REL_Y, iy)
            mouse.syn()

    if args.gestures:
        @device.on_gesture
        def on_gesture(g):
            name = g.name if hasattr(g, "name") else str(g)
            print(f"  Gesture: {name}")

    print(f"\n{'=' * 50}")
    print(f"  PRODILINK AIR MOUSE ACTIVE")
    print(f"  Move your hand to control the pointer")
    print(f"  Press Ctrl+C to stop")
    print(f"{'=' * 50}\n")

    try:
        await device.stream()
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n\nShutting down...")

    await device.disable_navigation()
    await device.set_firmware_target("nav_to_app", False)
    if args.gestures:
        await device.disable_gestures()
    await device.disable_snc()
    await device.disconnect()
    mouse.close()
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
