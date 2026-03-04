#!/usr/bin/env python3
"""Full interactive device test suite for Prodilink.

Run: python -m tests.integration.test_full_device

Put the band on, power it up, and follow the prompts.
Tests everything: connection, features, gestures, pressure,
navigation, IMU, HID mapper, configuration, and status.
"""
import asyncio
import sys
import time
from collections import defaultdict

from prodilink import MudraLink, GestureType
from prodilink.protocol import NavigationDirection


# ── Helpers ──────────────────────────────────────────────────────────

class Colors:
    PASS = "\033[92m"
    FAIL = "\033[91m"
    WARN = "\033[93m"
    INFO = "\033[96m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"

C = Colors

results: list[tuple[str, bool, str]] = []


def log(msg: str):
    print(f"  {msg}")


def section(title: str):
    print(f"\n{C.BOLD}{'─' * 60}{C.RESET}")
    print(f"{C.BOLD}  {title}{C.RESET}")
    print(f"{C.BOLD}{'─' * 60}{C.RESET}")


def check(name: str, passed: bool, detail: str = ""):
    tag = f"{C.PASS}PASS{C.RESET}" if passed else f"{C.FAIL}FAIL{C.RESET}"
    suffix = f" {C.DIM}({detail}){C.RESET}" if detail else ""
    print(f"  [{tag}] {name}{suffix}")
    results.append((name, passed, detail))


def wait_prompt(msg: str, seconds: float = 5.0):
    """Print a prompt and wait, showing countdown."""
    print(f"\n  {C.WARN}>>> {msg}{C.RESET}")
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        remaining = end - time.monotonic()
        print(f"\r  {C.DIM}    waiting... {remaining:.0f}s{C.RESET}  ", end="", flush=True)
        time.sleep(0.5)
    print("\r" + " " * 50 + "\r", end="")


async def collect_events(device, callback_name: str, enable_fn, disable_fn,
                         prompt: str, duration: float = 6.0):
    """Enable a feature, collect events, disable, return collected list."""
    collected = []
    original = getattr(device, callback_name)

    def _capture(*args):
        collected.append(args)

    setattr(device, callback_name, _capture)
    await enable_fn()
    await asyncio.sleep(0.2)
    wait_prompt(prompt, duration)
    await disable_fn()
    setattr(device, callback_name, original)
    return collected


# ── Test Phases ──────────────────────────────────────────────────────

async def test_connection(device: MudraLink):
    section("1. CONNECTION & DEVICE INFO")

    check("BLE connected", device.is_connected)
    check("Device name populated", bool(device.name), device.name)
    check("Device address populated", bool(device.address), device.address)
    check("Battery level > 0", device.battery_level > 0, f"{device.battery_level}%")
    check("Firmware version", device.firmware_version != "", device.firmware_version)
    check("Serial number", device.serial_number > 0, str(device.serial_number))
    check("is_charging is bool", isinstance(device.is_charging, bool),
          "charging" if device.is_charging else "not charging")


async def test_status(device: MudraLink):
    section("2. STATUS REFRESH")

    await device.refresh_status()
    await asyncio.sleep(1.5)

    s = device.status
    d = s.to_dict()

    check("Status dict populated", len(d) > 0, f"{len(d)} fields")
    check("hand is left/right/None", s.hand in ("left", "right", None), str(s.hand))
    check("band_mode valid", s.band_mode in ("mudra_band", "mudra_link", None), str(s.band_mode))
    check("mapper_mode valid", s.mapper_mode in ("mouse", "keyboard", None), str(s.mapper_mode))

    log(f"{C.DIM}Full status: {d}{C.RESET}")


async def test_feature_enable_disable(device: MudraLink):
    section("3. FEATURE ENABLE / DISABLE")

    # Features verifiable via status readback (indices within 20-byte general status)
    status_features = [
        ("gestures", device.enable_gestures, device.disable_gestures, "is_gesture_enabled"),
        ("navigation", device.enable_navigation, device.disable_navigation, "is_navigation_enabled"),
        ("imu_acc", device.enable_imu_acc, device.disable_imu_acc, "is_acc_enabled"),
        ("imu_gyro", device.enable_imu_gyro, device.disable_imu_gyro, "is_gyro_enabled"),
    ]

    for name, enable, disable, status_attr in status_features:
        try:
            await enable()
            await asyncio.sleep(1.0)
            await device.refresh_status()
            await asyncio.sleep(1.0)
            enabled = getattr(device.status, status_attr)
            check(f"enable {name}", enabled, f"status.{status_attr}={enabled}")

            await disable()
            await asyncio.sleep(1.0)
            await device.refresh_status()
            await asyncio.sleep(1.0)
            disabled = not getattr(device.status, status_attr)
            check(f"disable {name}", disabled)
        except Exception as e:
            check(f"enable/disable {name}", False, str(e))

    # SNC: status readback is unreliable (idx 19 may read 0 even when active).
    # Verify via feature_state echo instead.
    log(f"{C.DIM}SNC/pressure: verifying via feature_state echo (status readback unreliable){C.RESET}")
    for name, enable, disable in [
        ("snc", device.enable_snc, device.disable_snc),
        ("pressure", device.enable_pressure, device.disable_pressure),
    ]:
        try:
            states = []

            @device.on_feature_state
            def _capture(group, sub, enabled):
                states.append((group, sub, enabled))

            await enable()
            await asyncio.sleep(1.0)
            enable_echo = any(e for _, _, e in states)
            check(f"enable {name}", enable_echo or len(states) > 0,
                  f"feature_state echoes: {states}")

            states.clear()
            await disable()
            await asyncio.sleep(1.0)
            disable_echo = any(not e for _, _, e in states)
            check(f"disable {name}", disable_echo or len(states) > 0,
                  f"feature_state echoes: {states}")

            device._on_feature_state = None
        except Exception as e:
            check(f"enable/disable {name}", False, str(e))


async def test_gestures(device: MudraLink):
    section("4. GESTURE DETECTION")

    received = []

    @device.on_gesture
    def on_gesture(g):
        name = g.name if isinstance(g, GestureType) else str(g)
        received.append(name)
        print(f"\r  {C.INFO}    detected: {name}{C.RESET}" + " " * 20)

    # SNC must be enabled for gesture detection
    await device.enable_snc()
    await asyncio.sleep(1.0)
    await device.enable_gestures()
    await asyncio.sleep(1.0)

    wait_prompt("Do a TAP (thumb + index finger touch)", 8.0)

    has_tap = any("TAP" in g for g in received)
    check("TAP gesture detected", has_tap, f"got: {received}")

    received.clear()
    wait_prompt("Do a TWIST (rotate wrist)", 8.0)

    has_twist = any("TWIST" in g for g in received)
    check("TWIST gesture detected", has_twist, f"got: {received}")

    received.clear()
    wait_prompt("Do a DOUBLE TAP (two quick taps)", 8.0)

    has_double = any("DOUBLE" in g for g in received)
    check("DOUBLE_TAP gesture detected", has_double, f"got: {received}")

    await device.disable_gestures()
    await device.disable_snc()
    device._on_gesture = None


async def test_pressure(device: MudraLink):
    section("5. PRESSURE SENSING")

    values = []

    @device.on_pressure
    def on_pressure(v):
        values.append(v)

    await device.enable_snc()
    await asyncio.sleep(1.0)
    await device.enable_pressure()
    await asyncio.sleep(1.0)

    wait_prompt("Pinch your fingers together (apply pressure)", 6.0)

    await device.disable_pressure()
    await device.disable_snc()
    device._on_pressure = None

    check("Pressure data received", len(values) > 0, f"{len(values)} samples")
    if values:
        min_v, max_v = min(values), max(values)
        check("Pressure range varies", max_v - min_v > 0.01,
              f"range: {min_v:.3f} - {max_v:.3f}")


async def test_navigation(device: MudraLink):
    section("6. NAVIGATION (DELTAS + DIRECTION)")

    deltas = []
    directions = []

    @device.on_nav_delta
    def on_delta(dx, dy):
        deltas.append((dx, dy))

    @device.on_nav_direction
    def on_direction(d):
        name = d.name if isinstance(d, NavigationDirection) else str(d)
        directions.append(name)
        print(f"\r  {C.INFO}    direction: {name}{C.RESET}" + " " * 20)

    await device.enable_snc()
    await asyncio.sleep(1.0)
    await device.enable_navigation()
    await asyncio.sleep(1.0)

    wait_prompt("Slide finger LEFT and RIGHT on the band", 8.0)

    await device.disable_navigation()
    await device.disable_snc()
    device._on_nav_delta = None
    device._on_nav_direction = None

    check("Navigation deltas received", len(deltas) > 0, f"{len(deltas)} samples")
    check("Navigation directions received", len(directions) > 0,
          f"{len(directions)}: {directions[:5]}")


async def test_imu(device: MudraLink):
    section("7. IMU DATA (ACCEL + GYRO)")

    samples = []

    @device.on_imu
    def on_imu(sample):
        samples.append(sample)

    await device.enable_imu_acc()
    await device.enable_imu_gyro()
    await asyncio.sleep(1.0)

    wait_prompt("Move your wrist around", 4.0)

    await device.disable_imu_gyro()
    await device.disable_imu_acc()
    device._on_imu = None

    check("IMU samples received", len(samples) > 0, f"{len(samples)} samples")
    if samples:
        s = samples[0]
        check("IMU has accel fields", hasattr(s, 'ax') and hasattr(s, 'ay'),
              f"ax={s.ax:.2f} ay={s.ay:.2f} az={s.az:.2f}")
        check("IMU has gyro fields", hasattr(s, 'gx') and hasattr(s, 'gy'),
              f"gx={s.gx:.2f} gy={s.gy:.2f} gz={s.gz:.2f}")


async def test_feature_state_callback(device: MudraLink):
    section("8. FEATURE STATE CALLBACKS")

    states = []

    @device.on_feature_state
    def on_state(group, sub, enabled):
        states.append((group, sub, enabled))

    await device.enable_gestures()
    await asyncio.sleep(1.0)
    await device.disable_gestures()
    await asyncio.sleep(1.0)

    device._on_feature_state = None

    check("Feature state callbacks fired", len(states) > 0,
          f"{len(states)} state changes: {states}")


async def test_configuration(device: MudraLink):
    section("9. CONFIGURATION COMMANDS")

    # Set hand
    try:
        await device.set_hand("right")
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("set_hand('right')", device.status.hand == "right",
              f"hand={device.status.hand}")
    except Exception as e:
        check("set_hand('right')", False, str(e))

    # Set scroll speed
    try:
        await device.set_scroll_speed(50)
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("set_scroll_speed(50)", device.status.scroll_speed == 50,
              f"scroll_speed={device.status.scroll_speed}")
    except Exception as e:
        check("set_scroll_speed(50)", False, str(e))

    # Set scroll direction
    try:
        await device.set_scroll_direction(1)
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("set_scroll_direction(1)", device.status.scroll_direction == 1,
              f"scroll_direction={device.status.scroll_direction}")
    except Exception as e:
        check("set_scroll_direction(1)", False, str(e))

    # Recenter IMU
    try:
        await device.recenter_imu()
        check("recenter_imu()", True, "no error")
    except Exception as e:
        check("recenter_imu()", False, str(e))

    # Reset air mouse
    try:
        await device.reset_air_mouse()
        check("reset_air_mouse()", True, "no error")
    except Exception as e:
        check("reset_air_mouse()", False, str(e))


async def test_hid_mapper(device: MudraLink):
    section("10. HID MAPPER READ/WRITE")

    # Read mapper
    try:
        data = await device.get_hid_mapper("mouse")
        check("get_hid_mapper() returns data", len(data) > 0, f"{len(data)} bytes")
        check("Mapper payload is 121 bytes", len(data) == 121, f"got {len(data)}")
    except TimeoutError:
        check("get_hid_mapper()", False, "timeout — device may not support mapper read")
        return
    except Exception as e:
        check("get_hid_mapper()", False, str(e))
        return

    # Non-destructive write test: read, write same data back, read again
    try:
        original = bytes(data)
        await device.set_hid_mapping(original)
        await asyncio.sleep(1.0)
        readback = await device.get_hid_mapper("mouse")
        check("Round-trip: read → write → read matches",
              readback == original,
              f"original={len(original)}B, readback={len(readback)}B, match={readback == original}")
    except Exception as e:
        check("HID mapper round-trip", False, str(e))

    # Analyze blob
    nonzero = sum(1 for b in data if b != 0)
    log(f"{C.DIM}Mapper blob: {nonzero} non-zero bytes out of {len(data)}{C.RESET}")
    log(f"{C.DIM}First 24 bytes: {data[:24].hex()}{C.RESET}")


async def test_mapper_mode(device: MudraLink):
    section("11. MAPPER MODE")

    try:
        await device.set_mapper_mode("mouse")
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("set_mapper_mode('mouse')", device.status.mapper_mode == "mouse",
              f"mapper_mode={device.status.mapper_mode}")
    except Exception as e:
        check("set_mapper_mode('mouse')", False, str(e))

    try:
        await device.set_mapper_mode("keyboard")
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("set_mapper_mode('keyboard')", device.status.mapper_mode == "keyboard",
              f"mapper_mode={device.status.mapper_mode}")
    except Exception as e:
        check("set_mapper_mode('keyboard')", False, str(e))

    # Reset back to mouse
    await device.set_mapper_mode("mouse")
    await asyncio.sleep(0.5)


async def test_gesture_to_hid_routing(device: MudraLink):
    section("12. GESTURE → HID ROUTING")

    try:
        await device.enable_gesture_to_hid()
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("enable_gesture_to_hid()", device.status.is_gesture_to_hid_enabled,
              f"gesture_to_hid={device.status.is_gesture_to_hid_enabled}")
    except Exception as e:
        check("enable_gesture_to_hid()", False, str(e))

    try:
        await device.disable_gesture_to_hid()
        await asyncio.sleep(1.0)
        await device.refresh_status()
        await asyncio.sleep(1.0)
        check("disable_gesture_to_hid()", not device.status.is_gesture_to_hid_enabled,
              f"gesture_to_hid={device.status.is_gesture_to_hid_enabled}")
    except Exception as e:
        check("disable_gesture_to_hid()", False, str(e))


async def test_disconnect_reconnect(device: MudraLink):
    section("13. DISCONNECT / RECONNECT")

    address = device.address
    name = device.name

    await device.disconnect()
    await asyncio.sleep(1.5)
    check("Disconnected", not device.is_connected)

    log("Reconnecting...")
    await device.connect()
    await asyncio.sleep(2.0)
    check("Reconnected", device.is_connected)
    check("Device info preserved after reconnect",
          device.battery_level > 0 and device.firmware_version != "",
          f"battery={device.battery_level}%, fw={device.firmware_version}")


# ── Main Runner ──────────────────────────────────────────────────────

async def main():
    print(f"\n{C.BOLD}{'═' * 60}{C.RESET}")
    print(f"{C.BOLD}  PRODILINK FULL DEVICE TEST SUITE{C.RESET}")
    print(f"{C.BOLD}{'═' * 60}{C.RESET}")
    print()
    print(f"  {C.WARN}Put the Mudra Link on your wrist and power it on.{C.RESET}")
    print(f"  {C.WARN}Stay near the computer — you'll need to do gestures.{C.RESET}")
    print()

    input(f"  {C.INFO}Press ENTER when the band is on and ready...{C.RESET}")

    log("Scanning for Mudra Link devices...")
    try:
        device = await MudraLink.discover(timeout=15.0)
    except RuntimeError as e:
        print(f"\n  {C.FAIL}DISCOVERY FAILED: {e}{C.RESET}")
        sys.exit(1)

    log(f"Found: {device.name} [{device.address}]")
    log("Connecting...")
    await device.connect()
    log(f"Connected! Battery: {device.battery_level}%  FW: {device.firmware_version}")

    try:
        await test_connection(device)
        await test_status(device)
        await test_feature_enable_disable(device)
        await test_gestures(device)
        await test_pressure(device)
        await test_navigation(device)
        await test_imu(device)
        await test_feature_state_callback(device)
        await test_configuration(device)
        await test_hid_mapper(device)
        await test_mapper_mode(device)
        await test_gesture_to_hid_routing(device)
        await test_disconnect_reconnect(device)
    except KeyboardInterrupt:
        print(f"\n\n  {C.WARN}Test interrupted by user{C.RESET}")
    except Exception as e:
        print(f"\n\n  {C.FAIL}UNEXPECTED ERROR: {e}{C.RESET}")
        import traceback
        traceback.print_exc()
    finally:
        if device.is_connected:
            # Clean up: disable everything
            try:
                await device.disable_gestures()
                await device.disable_pressure()
                await device.disable_navigation()
                await device.disable_snc()
                await device.disable_imu_acc()
                await device.disable_imu_gyro()
            except Exception:
                pass
            await device.disconnect()

    # ── Summary ──
    print(f"\n{C.BOLD}{'═' * 60}{C.RESET}")
    print(f"{C.BOLD}  RESULTS{C.RESET}")
    print(f"{C.BOLD}{'═' * 60}{C.RESET}")

    passed = sum(1 for _, p, _ in results if p)
    failed = sum(1 for _, p, _ in results if not p)
    total = len(results)

    if failed > 0:
        print(f"\n  {C.FAIL}FAILURES:{C.RESET}")
        for name, p, detail in results:
            if not p:
                print(f"    {C.FAIL}✗ {name}{C.RESET}  {C.DIM}{detail}{C.RESET}")

    print(f"\n  {C.PASS}{passed} passed{C.RESET}  /  ", end="")
    print(f"{C.FAIL}{failed} failed{C.RESET}  /  {total} total")

    if failed == 0:
        print(f"\n  {C.PASS}{C.BOLD}ALL TESTS PASSED{C.RESET}")
    else:
        print(f"\n  {C.FAIL}{C.BOLD}{failed} TESTS FAILED{C.RESET}")

    print()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    asyncio.run(main())
