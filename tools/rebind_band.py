#!/usr/bin/env python3
"""Mudra Link HID Rebind Tool — configure the band's built-in HID mappings.

The Mudra Link has a built-in BLE HID profile. When gesture_to_hid is enabled,
gestures trigger HID reports (keystrokes or mouse actions) directly from the
band firmware — no host software required.

This tool lets you:
  - View current HID configuration (routing, mapper mode, etc.)
  - Enable/disable gesture → HID and navigation → HID routing
  - Switch between mouse and keyboard mapper modes
  - Dump raw HID mapper data (122-byte blob) for analysis
  - Write HID mapper data back to the device
  - Reset mapper to factory defaults

Usage:
    python tools/rebind_band.py                  # interactive status dump
    python tools/rebind_band.py status           # show HID config
    python tools/rebind_band.py enable           # enable gesture_to_hid
    python tools/rebind_band.py disable          # disable gesture_to_hid
    python tools/rebind_band.py mode mouse       # set mouse mapper mode
    python tools/rebind_band.py mode keyboard    # set keyboard mapper mode
    python tools/rebind_band.py dump             # dump raw mapper data (hex)
    python tools/rebind_band.py dump -o file.bin # dump mapper data to file
    python tools/rebind_band.py load file.bin    # load mapper data from file
    python tools/rebind_band.py reset            # reset mapper to defaults
    python tools/rebind_band.py monitor          # live monitor HID events
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add prodilink to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prodilink import MudraLink


async def cmd_status(device: MudraLink):
    """Show current HID configuration."""
    await device.refresh_status()
    await asyncio.sleep(0.3)

    s = device.status
    print(f"\n  Device:            {device.name}")
    print(f"  Address:           {device.address}")
    print(f"  Firmware:          {device.firmware_version}")
    print(f"  Battery:           {device.battery_level}%")
    print()
    print(f"  Gesture → HID:    {'ENABLED' if s.is_gesture_to_hid_enabled else 'disabled'}")
    print(f"  Nav → HID:        {'ENABLED' if s.is_nav_to_hid_enabled else 'disabled'}")
    print(f"  Nav → App:        {'ENABLED' if s.is_nav_to_app_enabled else 'disabled'}")
    print(f"  Mapper Mode:      {s.mapper_mode}")
    print(f"  Hand:             {s.hand}")
    print(f"  Band Mode:        {s.band_mode}")
    print(f"  Pointer Speed:    {s.pointer_speed}")
    print(f"  Scroll Speed:     {s.scroll_speed}")
    print(f"  HID Frequency:    {s.hid_frequency}")
    print()

    if s.is_gesture_to_hid_enabled:
        print("  Band is actively sending HID reports for gestures.")
        print("  It works as a standalone BLE input device.")
    else:
        print("  Gesture → HID is disabled. The band is not sending HID reports.")
        print("  Run: python tools/rebind_band.py enable")
    print()


async def cmd_enable(device: MudraLink, args):
    """Enable HID routing."""
    await device.enable_gesture_to_hid()
    print("Gesture → HID: ENABLED")

    if args.nav:
        await device.enable_nav_to_hid()
        print("Nav → HID:     ENABLED")

    # Enable required features
    await device.enable_snc()
    await asyncio.sleep(0.1)
    await device.enable_gestures()
    print("SNC + Gestures: enabled")

    if args.nav:
        await device.enable_navigation()
        print("Navigation: enabled")

    print("\nBand is now sending HID reports. Pair it with any BLE device.")


async def cmd_disable(device: MudraLink, args):
    """Disable HID routing."""
    await device.disable_gesture_to_hid()
    print("Gesture → HID: disabled")

    if args.nav:
        await device.disable_nav_to_hid()
        print("Nav → HID:     disabled")


async def cmd_mode(device: MudraLink, mode: str):
    """Switch mapper mode."""
    await device.set_mapper_mode(mode)
    print(f"Mapper mode set to: {mode}")

    # Refresh and confirm
    await asyncio.sleep(0.2)
    await device.refresh_status()
    await asyncio.sleep(0.3)
    print(f"Device reports:     {device.status.mapper_mode}")


async def cmd_dump(device: MudraLink, args):
    """Dump raw HID mapper data."""
    mode = args.mapper or "mouse"
    print(f"Requesting {mode} mapper data...")

    try:
        data = await device.get_hid_mapper(mode, timeout=5.0)
    except TimeoutError:
        print("ERROR: No mapper data response from device.", file=sys.stderr)
        print("Make sure gesture/SNC are enabled on the device.", file=sys.stderr)
        return

    if args.output:
        Path(args.output).write_bytes(data)
        print(f"Saved {len(data)} bytes to {args.output}")
    else:
        print(f"\n{mode.upper()} MAPPER DATA ({len(data)} bytes):")
        print(f"Tag: 0x{data[0]:02x}")
        print()
        _hexdump(data)

    # Also try to decode known fields
    print(f"\nPayload analysis ({len(data) - 1} bytes after tag):")
    _analyze_mapper(data)


async def cmd_load(device: MudraLink, args):
    """Load HID mapper data from file."""
    path = Path(args.file)
    if not path.exists():
        print(f"ERROR: {path} not found", file=sys.stderr)
        return

    data = path.read_bytes()
    print(f"Read {len(data)} bytes from {path}")

    # If the file contains the full 122-byte blob (with 0x03 tag), strip tag
    if len(data) == 122 and data[0] == 0x03:
        payload = data[1:]
        print("Detected 0x03 tag prefix, stripping (sending payload only)")
    else:
        payload = data

    print(f"Writing {len(payload)} bytes of mapper data to device...")
    await device.set_hid_mapping(payload)
    print("Done. Mapper data written to device.")

    # Verify by reading back
    await asyncio.sleep(0.3)
    print("\nVerifying... reading back mapper data:")
    try:
        readback = await device.get_hid_mapper(timeout=5.0)
        if readback[1:] == payload or readback == data:
            print("VERIFIED: readback matches written data.")
        else:
            print("WARNING: readback differs from written data!")
            _hexdump(readback)
    except TimeoutError:
        print("Could not verify (no response).")


async def cmd_reset(device: MudraLink):
    """Reset mapper to factory defaults."""
    await device.reset_mapper()
    print("Mapper reset to factory defaults.")

    await asyncio.sleep(0.3)
    await device.refresh_status()
    await asyncio.sleep(0.3)
    print(f"Mapper mode: {device.status.mapper_mode}")


async def cmd_monitor(device: MudraLink):
    """Monitor HID-related events in real time."""
    await device.enable_snc()
    await asyncio.sleep(0.1)
    await device.enable_gestures()

    count = 0

    @device.on_gesture
    def on_gesture(gesture):
        nonlocal count
        count += 1
        name = gesture.name if hasattr(gesture, "name") else str(gesture)
        hid_active = device.status.is_gesture_to_hid_enabled
        marker = " → HID" if hid_active else ""
        print(f"  [{count:4d}] {name}{marker}")

    @device.on_mapper_data
    def on_mapper(data):
        print(f"  [MAPPER] Received {len(data)} bytes: {data[:8].hex()}...")

    print(f"Monitoring {device.name} (Ctrl+C to stop)...")
    print(f"Gesture → HID: {'ENABLED' if device.status.is_gesture_to_hid_enabled else 'disabled'}")
    print()

    try:
        await device.stream()
    except asyncio.CancelledError:
        pass

    print(f"\n{count} gesture(s) received.")


def _hexdump(data: bytes, width: int = 16):
    """Print a hex dump of bytes."""
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"  {offset:04x}  {hex_part:<{width * 3}}  {ascii_part}")


def _analyze_mapper(data: bytes):
    """Best-effort analysis of the 122-byte mapper blob."""
    if len(data) < 2:
        print("  (too short to analyze)")
        return

    tag = data[0]
    payload = data[1:]
    print(f"  Tag:           0x{tag:02x}")
    print(f"  Payload size:  {len(payload)} bytes")

    # Check for all-zeros
    nonzero = sum(1 for b in payload if b != 0)
    print(f"  Non-zero bytes: {nonzero} / {len(payload)}")

    if nonzero == 0:
        print("  (mapper appears empty / all zeros)")
        return

    # Try to identify structure by looking for repeating patterns
    # With 20 gesture types, 121 bytes / 20 = ~6 bytes per gesture
    # Hypothesis: each gesture maps to a 6-byte entry
    print("\n  Potential per-gesture entries (6 bytes each, 20 gestures):")
    gesture_names = [
        "TAP", "DOUBLE_TAP", "TWIST", "DOUBLE_TWIST",
        "LEFT_PINCH", "RIGHT_PINCH", "UP_PINCH", "DOWN_PINCH",
        "REV_L_PINCH", "REV_R_PINCH", "REV_U_PINCH", "REV_D_PINCH",
        "REV_PINCH", "REV_DBL_TAP", "ROLL_LEFT", "ROLL_RIGHT",
        "PINCH_IN", "PINCH_OUT", "SHORT_TAP", "REV_TAP",
    ]
    for i, name in enumerate(gesture_names):
        start = i * 6
        if start + 6 <= len(payload):
            entry = payload[start : start + 6]
            hex_str = " ".join(f"{b:02x}" for b in entry)
            if any(b != 0 for b in entry):
                print(f"    [{i:2d}] {name:14s}  {hex_str}")

    # Check remaining bytes after 120
    if len(payload) > 120:
        remaining = payload[120:]
        hex_str = " ".join(f"{b:02x}" for b in remaining)
        print(f"\n  Remaining byte(s): {hex_str}")


async def main():
    parser = argparse.ArgumentParser(
        prog="rebind_band",
        description="Configure the Mudra Link's built-in HID mappings",
    )
    parser.add_argument("--address", help="Device BLE address (skip discovery)")

    sub = parser.add_subparsers(dest="command")

    # status
    sub.add_parser("status", help="Show HID configuration")

    # enable
    enable_p = sub.add_parser("enable", help="Enable gesture → HID routing")
    enable_p.add_argument("--nav", action="store_true", help="Also enable navigation → HID")

    # disable
    disable_p = sub.add_parser("disable", help="Disable gesture → HID routing")
    disable_p.add_argument("--nav", action="store_true", help="Also disable navigation → HID")

    # mode
    mode_p = sub.add_parser("mode", help="Set mapper mode (mouse/keyboard)")
    mode_p.add_argument("mapper_mode", choices=["mouse", "keyboard"])

    # dump
    dump_p = sub.add_parser("dump", help="Dump raw HID mapper data")
    dump_p.add_argument("--mapper", choices=["mouse", "keyboard"], default="mouse")
    dump_p.add_argument("-o", "--output", help="Output file path")

    # load
    load_p = sub.add_parser("load", help="Load HID mapper data from file")
    load_p.add_argument("file", help="Binary file with mapper data")

    # reset
    sub.add_parser("reset", help="Reset mapper to factory defaults")

    # monitor
    sub.add_parser("monitor", help="Monitor HID events in real time")

    args = parser.parse_args()

    # Default to status if no subcommand
    if args.command is None:
        args.command = "status"

    # Connect
    print("Connecting to Mudra Link...")
    if args.address:
        device = MudraLink.from_address(args.address)
    else:
        device = await MudraLink.discover()
    await device.connect()
    print(f"Connected: {device.name}")

    try:
        match args.command:
            case "status":
                await cmd_status(device)
            case "enable":
                await cmd_enable(device, args)
            case "disable":
                await cmd_disable(device, args)
            case "mode":
                await cmd_mode(device, args.mapper_mode)
            case "dump":
                await cmd_dump(device, args)
            case "load":
                await cmd_load(device, args)
            case "reset":
                await cmd_reset(device)
            case "monitor":
                await cmd_monitor(device)
    finally:
        await device.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted.")
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
