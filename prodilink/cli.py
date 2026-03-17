"""Prodilink CLI - command-line interface for Mudra Link.

Usage:
    prodilink scan                    # find nearby devices
    prodilink info                    # connect and show device info
    prodilink gestures                # stream gesture events
    prodilink gestures --directional  # with directional pinch detection
    prodilink airmouse                # virtual air mouse via uinput
    prodilink rebind                  # show HID config
    prodilink rebind enable           # enable gesture → HID
    prodilink rebind disable          # disable gesture → HID
    prodilink rebind mode mouse       # set mouse mapper
    prodilink rebind mode keyboard    # set keyboard mapper
    prodilink rebind dump             # dump mapper data
    prodilink rebind reset            # reset to defaults
    prodilink serve                   # start web UI server
    prodilink serve --port 9000       # custom port
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from . import __version__


def main():
    parser = argparse.ArgumentParser(
        prog="prodilink",
        description="Open-source Mudra Link controller",
    )
    parser.add_argument("--version", action="version", version=f"prodilink {__version__}")
    sub = parser.add_subparsers(dest="command")

    # scan
    scan_p = sub.add_parser("scan", help="Scan for Mudra devices")
    scan_p.add_argument("--timeout", type=float, default=10.0, help="Scan timeout in seconds")

    # info
    info_p = sub.add_parser("info", help="Show device info")
    info_p.add_argument("--address", help="Device address (skip discovery)")

    # gestures
    gest_p = sub.add_parser("gestures", help="Stream gesture events")
    gest_p.add_argument("--directional", action="store_true", help="Enable directional pinch")
    gest_p.add_argument("--address", help="Device address (skip discovery)")

    # airmouse
    am_p = sub.add_parser("airmouse", help="Virtual air mouse via uinput")
    am_p.add_argument("--speed", type=float, default=1.0, help="Pointer speed multiplier")
    am_p.add_argument("--no-invert-y", action="store_true", help="Don't invert Y axis")
    am_p.add_argument("--address", help="Device address (skip discovery)")
    am_p.add_argument("--gestures", action="store_true", help="Also stream gestures")

    # rebind
    rebind_p = sub.add_parser("rebind", help="Configure band HID mappings")
    rebind_p.add_argument("--address", help="Device address (skip discovery)")
    rebind_sub = rebind_p.add_subparsers(dest="rebind_command")

    rebind_sub.add_parser("status", help="Show HID configuration")

    rebind_enable = rebind_sub.add_parser("enable", help="Enable gesture → HID")
    rebind_enable.add_argument("--nav", action="store_true", help="Also enable nav → HID")

    rebind_disable = rebind_sub.add_parser("disable", help="Disable gesture → HID")
    rebind_disable.add_argument("--nav", action="store_true", help="Also disable nav → HID")

    rebind_mode = rebind_sub.add_parser("mode", help="Set mapper mode")
    rebind_mode.add_argument("mapper_mode", choices=["mouse", "keyboard"])

    rebind_dump = rebind_sub.add_parser("dump", help="Dump raw mapper data")
    rebind_dump.add_argument("--mapper", choices=["mouse", "keyboard"], default="mouse")
    rebind_dump.add_argument("-o", "--output", help="Output file path")

    rebind_load = rebind_sub.add_parser("load", help="Load mapper data from file")
    rebind_load.add_argument("file", help="Binary file with mapper data")

    rebind_sub.add_parser("reset", help="Reset mapper to defaults")
    rebind_sub.add_parser("monitor", help="Monitor HID events")

    # serve
    serve_p = sub.add_parser("serve", help="Start web UI server")
    serve_p.add_argument("--port", type=int, default=8765, help="WebSocket port (default: 8765)")
    serve_p.add_argument("--host", default="localhost", help="Bind address (default: localhost)")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    try:
        asyncio.run(_dispatch(args))
    except KeyboardInterrupt:
        print("\nInterrupted.")
    except Exception as e:
        from .exceptions import ProdiLinkError
        if isinstance(e, ProdiLinkError):
            print(f"Error: {e}", file=sys.stderr)
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


async def _dispatch(args):
    match args.command:
        case "scan":
            await _cmd_scan(args)
        case "info":
            await _cmd_info(args)
        case "gestures":
            await _cmd_gestures(args)
        case "airmouse":
            await _cmd_airmouse(args)
        case "rebind":
            await _cmd_rebind(args)
        case "serve":
            await _cmd_serve(args)


async def _get_device(address=None):
    from .device import MudraLink
    from .ble import BleConnection
    if address:
        # Try bonded/scanned devices first for proper D-Bus details
        found = await BleConnection.discover(timeout=5.0)
        match = next((d for d in found if d.address == address), None)
        if match:
            return MudraLink(match)
        return MudraLink.from_address(address)
    return await MudraLink.discover()


async def _cmd_scan(args):
    from .ble import BleConnection
    print(f"Scanning for {args.timeout}s...")
    devices = await BleConnection.discover(args.timeout)
    if not devices:
        print("No Mudra devices found.")
        return
    for d in devices:
        print(f"  {d.name or 'Unknown':20s}  {d.address}")
    print(f"\n{len(devices)} device(s) found.")


async def _cmd_info(args):
    device = await _get_device(args.address)
    await device.connect()
    await device.refresh_status()
    await asyncio.sleep(0.3)

    print(f"Name:             {device.name}")
    print(f"Address:          {device.address}")
    print(f"Firmware:         {device.firmware_version}")
    print(f"Serial:           {device.serial_number}")
    print(f"Battery:          {device.battery_level}%")
    print(f"Charging:         {device.is_charging}")
    print(f"Hand:             {device.status.hand}")
    print(f"Band mode:        {device.status.band_mode}")
    print(f"Mapper mode:      {device.status.mapper_mode}")
    print(f"Gesture enabled:  {device.status.is_gesture_enabled}")
    print(f"SNC enabled:      {device.status.is_snc_enabled}")
    print(f"Nav enabled:      {device.status.is_navigation_enabled}")

    await device.disconnect()


async def _cmd_gestures(args):
    from .protocol import GestureType
    device = await _get_device(args.address)
    await device.connect()

    await device.enable_snc()
    await asyncio.sleep(0.2)
    await device.enable_gestures()

    if args.directional:
        await device.enable_directional_pinch()
        print("Directional pinch: enabled")

    count = 0

    @device.on_gesture
    def on_gesture(gesture):
        nonlocal count
        count += 1
        name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
        print(f"  [{count:4d}] {name}")

    print(f"Connected to {device.name}. Streaming gestures (Ctrl+C to stop)...\n")

    try:
        await device.stream()
    except asyncio.CancelledError:
        pass

    await device.disable_gestures()
    if args.directional:
        await device.disable_directional_pinch()
    await device.disable_snc()
    await device.disconnect()
    print(f"\n{count} gesture(s) received.")


async def _cmd_airmouse(args):
    try:
        import evdev
        from evdev import UInput, ecodes
    except ImportError:
        print("Error: python-evdev required. Install with: pip install evdev", file=sys.stderr)
        sys.exit(1)

    invert_y = not args.no_invert_y
    speed = args.speed

    # Create virtual mouse
    cap = {
        ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y, ecodes.REL_WHEEL],
        ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT, ecodes.BTN_MIDDLE],
    }
    mouse = UInput(cap, name="Prodilink Air Mouse", vendor=0x1234, product=0x5678)
    print(f"Virtual mouse: {mouse.device.path}")
    print(f"Speed: {speed}x  Invert Y: {invert_y}")

    device = await _get_device(args.address)
    await device.connect()
    print(f"Connected to {device.name} (FW {device.firmware_version}, Battery {device.battery_level}%)")

    # Route nav to app (not HID) so we control the pointer
    await device.set_firmware_target("nav_to_hid", False)
    await asyncio.sleep(0.1)
    await device.set_firmware_target("nav_to_app", True)
    await asyncio.sleep(0.1)
    await device.enable_snc()
    await asyncio.sleep(0.2)
    await device.enable_navigation()
    await asyncio.sleep(0.2)

    if args.gestures:
        await device.enable_gestures()
        await asyncio.sleep(0.2)

    acc_x, acc_y = 0.0, 0.0

    @device.on_nav_delta
    def on_delta(dx, dy):
        nonlocal acc_x, acc_y
        if invert_y:
            dy = -dy
        acc_x += dx * speed
        acc_y += dy * speed
        ix, iy = int(acc_x), int(acc_y)
        if ix or iy:
            acc_x -= ix
            acc_y -= iy
            mouse.write(ecodes.EV_REL, ecodes.REL_X, ix)
            mouse.write(ecodes.EV_REL, ecodes.REL_Y, iy)
            mouse.syn()

    if args.gestures:
        from .protocol import GestureType
        count = 0

        @device.on_gesture
        def on_gesture(g):
            nonlocal count
            count += 1
            name = g.name if isinstance(g, GestureType) else str(g)
            print(f"  [{count:4d}] {name}")

    print(f"\nAir mouse active. Ctrl+C to stop.\n")

    try:
        await device.stream()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass

    await device.disable_navigation()
    await device.set_firmware_target("nav_to_app", False)
    if args.gestures:
        await device.disable_gestures()
    await device.disable_snc()
    await device.disconnect()
    mouse.close()
    print("\nDone.")


# ---------------------------------------------------------------------------
# rebind subcommands (inlined from tools/rebind_band.py)
# ---------------------------------------------------------------------------

async def _cmd_rebind(args):
    """Dispatch rebind subcommands."""
    address = getattr(args, "address", None)
    device = await _get_device(address)
    await device.connect()

    try:
        subcmd = args.rebind_command or "status"
        match subcmd:
            case "status":
                await _rebind_status(device)
            case "enable":
                await _rebind_enable(device, args)
            case "disable":
                await _rebind_disable(device, args)
            case "mode":
                await _rebind_mode(device, args.mapper_mode)
            case "dump":
                await _rebind_dump(device, args)
            case "load":
                await _rebind_load(device, args)
            case "reset":
                await _rebind_reset(device)
            case "monitor":
                await _rebind_monitor(device)
    finally:
        await device.disconnect()


async def _rebind_status(device):
    """Show current HID configuration."""
    await device.refresh_status()
    await asyncio.sleep(0.3)

    s = device.status
    print(f"\n  Device:            {device.name}")
    print(f"  Address:           {device.address}")
    print(f"  Firmware:          {device.firmware_version}")
    print(f"  Battery:           {device.battery_level}%")
    print()
    print(f"  Gesture -> HID:   {'ENABLED' if s.is_gesture_to_hid_enabled else 'disabled'}")
    print(f"  Nav -> HID:       {'ENABLED' if s.is_nav_to_hid_enabled else 'disabled'}")
    print(f"  Nav -> App:       {'ENABLED' if s.is_nav_to_app_enabled else 'disabled'}")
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
        print("  Gesture -> HID is disabled. The band is not sending HID reports.")
        print("  Run: prodilink rebind enable")
    print()


async def _rebind_enable(device, args):
    """Enable HID routing."""
    await device.enable_gesture_to_hid()
    print("Gesture -> HID: ENABLED")

    if args.nav:
        await device.enable_nav_to_hid()
        print("Nav -> HID:     ENABLED")

    # Enable required features
    await device.enable_snc()
    await asyncio.sleep(0.1)
    await device.enable_gestures()
    print("SNC + Gestures: enabled")

    if args.nav:
        await device.enable_navigation()
        print("Navigation: enabled")

    print("\nBand is now sending HID reports. Pair it with any BLE device.")


async def _rebind_disable(device, args):
    """Disable HID routing."""
    await device.disable_gesture_to_hid()
    print("Gesture -> HID: disabled")

    if args.nav:
        await device.disable_nav_to_hid()
        print("Nav -> HID:     disabled")


async def _rebind_mode(device, mode: str):
    """Switch mapper mode."""
    await device.set_mapper_mode(mode)
    print(f"Mapper mode set to: {mode}")

    # Refresh and confirm
    await asyncio.sleep(0.2)
    await device.refresh_status()
    await asyncio.sleep(0.3)
    print(f"Device reports:     {device.status.mapper_mode}")


async def _rebind_dump(device, args):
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
        print(f"\n{mode.upper()} MAPPER PAYLOAD ({len(data)} bytes):")
        print()
        print(_hexdump(data))

    # Also try to decode known fields
    print(f"\nPayload analysis ({len(data)} bytes):")
    _analyze_mapper_payload(data)


async def _rebind_load(device, args):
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
        if readback == payload:
            print("VERIFIED: readback matches written data.")
        else:
            print("WARNING: readback differs from written data!")
            print(_hexdump(readback))
    except TimeoutError:
        print("Could not verify (no response).")


async def _rebind_reset(device):
    """Reset mapper to defaults by setting mapper mode to mouse."""
    await device.set_mapper_mode("mouse")
    print("Mapper reset (set to mouse mode).")

    await asyncio.sleep(0.3)
    await device.refresh_status()
    await asyncio.sleep(0.3)
    print(f"Mapper mode: {device.status.mapper_mode}")


async def _rebind_monitor(device):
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
        marker = " -> HID" if hid_active else ""
        print(f"  [{count:4d}] {name}{marker}")

    @device.on_mapper_data
    def on_mapper(data):
        print(f"  [MAPPER] Received {len(data)} bytes: {data[:8].hex()}...")

    print(f"Monitoring {device.name} (Ctrl+C to stop)...")
    print(f"Gesture -> HID: {'ENABLED' if device.status.is_gesture_to_hid_enabled else 'disabled'}")
    print()

    try:
        await device.stream()
    except asyncio.CancelledError:
        pass

    print(f"\n{count} gesture(s) received.")


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _hexdump(data: bytes, width: int = 16) -> str:
    """Return a hex dump of bytes as a string."""
    lines = []
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"  {offset:04x}  {hex_part:<{width * 3}}  {ascii_part}")
    return "\n".join(lines)


def _analyze_mapper_payload(payload: bytes) -> None:
    """Best-effort analysis of the 121-byte mapper payload (tag already stripped)."""
    if len(payload) < 1:
        print("  (too short to analyze)")
        return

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


async def _cmd_serve(args):
    from .server import ProdiServer
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    server = ProdiServer(host=args.host, port=args.port)
    print(f"Prodilink Web UI: http://{args.host}:{args.port}/")
    print(f"WebSocket:        ws://{args.host}:{args.port}/")
    print(f"Press Ctrl+C to stop.\n")
    await server.run()


if __name__ == "__main__":
    main()
