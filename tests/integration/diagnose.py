#!/usr/bin/env python3
"""Diagnostic script — raw notification dump to debug feature enable failures.

Run: python -m tests.integration.diagnose
"""
import asyncio
import logging
import sys

logging.basicConfig(level=logging.DEBUG, format="%(name)s %(message)s")

from prodilink import MudraLink
from prodilink.commands import CommandBuilder


async def main():
    print("=== PRODILINK DIAGNOSTIC ===\n")
    print("Scanning...")

    device = await MudraLink.discover(timeout=15.0)
    print(f"Found: {device.name} [{device.address}]")
    print("Connecting...")
    await device.connect()
    print(f"Connected! Battery: {device.battery_level}%  FW: {device.firmware_version}")

    # Register raw command listener to see EVERY notification
    notifications = []

    @device.on_raw_command
    def raw_handler(data):
        hex_str = bytes(data).hex()
        notifications.append(hex_str)
        print(f"  [RAW] {hex_str} ({len(data)} bytes)")

    print("\n--- TEST 1: Enable SNC ---")
    notifications.clear()
    await device.enable_snc()
    print("  Sent enable_snc [06 00 01], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    print("\n--- TEST 2: Refresh status ---")
    notifications.clear()
    await device.refresh_status()
    print("  Sent get_general_status [75 01] + get_airmouse_status [75 02], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    # Dump raw status
    if device.status._general:
        gen = device.status._general
        print(f"\n  General status ({len(gen)} bytes): {bytes(gen).hex()}")
        print(f"    SNC (idx 19):       {gen[19] if len(gen) > 19 else 'N/A'}")
        print(f"    Gesture (idx 13):   {gen[13] if len(gen) > 13 else 'N/A'}")
        print(f"    Pressure (idx 23):  {gen[23] if len(gen) > 23 else 'N/A'}")
        print(f"    Navigation (idx 12):{gen[12] if len(gen) > 12 else 'N/A'}")
        print(f"    ACC (idx 3):        {gen[3] if len(gen) > 3 else 'N/A'}")
        print(f"    GYRO (idx 4):       {gen[4] if len(gen) > 4 else 'N/A'}")
    else:
        print("\n  WARNING: No general status received!")

    if device.status._airmouse:
        am = device.status._airmouse
        print(f"\n  Airmouse status ({len(am)} bytes): {bytes(am).hex()}")
        print(f"    Mapper mode (idx 5):   {am[5] if len(am) > 5 else 'N/A'}")
        print(f"    Hand (idx 9):          {am[9] if len(am) > 9 else 'N/A'}")
        print(f"    Scroll speed (idx 15): {am[15] if len(am) > 15 else 'N/A'}")
        print(f"    Scroll dir (idx 16):   {am[16] if len(am) > 16 else 'N/A'}")
    else:
        print("\n  WARNING: No airmouse status received!")

    print(f"\n  Status API: is_snc_enabled = {device.status.is_snc_enabled}")
    print(f"  Status API: is_gesture_enabled = {device.status.is_gesture_enabled}")

    print("\n--- TEST 3: Enable pressure ---")
    notifications.clear()
    await device.enable_pressure()
    print("  Sent enable_pressure [06 01 01], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    print("\n--- TEST 4: Enable gestures ---")
    notifications.clear()
    await device.enable_gestures()
    print("  Sent enable_gesture [07 08 01], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    print("\n--- TEST 5: Enable IMU acc ---")
    notifications.clear()
    await device.enable_imu_acc()
    print("  Sent enable_imu_acc [07 03 01], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    print("\n--- TEST 6: Enable navigation ---")
    notifications.clear()
    await device.enable_navigation()
    print("  Sent enable_navigation [07 07 01], waiting 1.5s...")
    await asyncio.sleep(1.5)
    print(f"  Notifications received: {len(notifications)}")

    print("\n--- TEST 7: Refresh status (all enabled) ---")
    notifications.clear()
    await device.refresh_status()
    await asyncio.sleep(1.5)

    if device.status._general:
        gen = device.status._general
        print(f"  General status: {bytes(gen).hex()}")
        print(f"    SNC={gen[19] if len(gen)>19 else '?'} "
              f"Gesture={gen[13] if len(gen)>13 else '?'} "
              f"Pressure={gen[23] if len(gen)>23 else '?'} "
              f"Nav={gen[12] if len(gen)>12 else '?'} "
              f"ACC={gen[3] if len(gen)>3 else '?'} "
              f"GYRO={gen[4] if len(gen)>4 else '?'}")
    else:
        print("  WARNING: No general status!")

    print("\n--- TEST 8: Set scroll speed 50 ---")
    print(f"  Sending raw bytes: {CommandBuilder.set_scroll_speed(50).hex()}")
    await device.set_scroll_speed(50)
    await asyncio.sleep(0.5)
    await device.refresh_status()
    await asyncio.sleep(1.0)
    print(f"  scroll_speed = {device.status.scroll_speed}")

    print("\n--- TEST 9: Set mapper mode keyboard ---")
    print(f"  Sending raw bytes: {CommandBuilder.set_mapper_mode(1).hex()}")
    await device.set_mapper_mode("keyboard")
    await asyncio.sleep(0.5)
    await device.refresh_status()
    await asyncio.sleep(1.0)
    print(f"  mapper_mode = {device.status.mapper_mode}")

    print("\n--- TEST 10: Gesture data (5s) ---")
    gestures = []

    @device.on_gesture
    def on_gesture(g):
        gestures.append(g)
        print(f"  GESTURE: {g}")

    print("  Enabling SNC + gestures...")
    await device.enable_snc()
    await asyncio.sleep(0.3)
    await device.enable_gestures()
    print("  DO A TAP NOW (5 seconds)...")
    await asyncio.sleep(5)
    print(f"  Got {len(gestures)} gestures")

    # Cleanup
    await device.disable_gestures()
    await device.disable_snc()
    await device.disable_pressure()
    await device.disable_navigation()
    await device.disable_imu_acc()
    await device.disconnect()
    print("\nDone.")


if __name__ == "__main__":
    asyncio.run(main())
