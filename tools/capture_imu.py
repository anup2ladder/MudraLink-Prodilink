"""IMU data capture tool for Mudra Link.

Connects to bonded device, enables each IMU stream one at a time,
captures raw bytes, and attempts to decode as signed-16-bit LE pairs.
Use this to discover the IMU byte format for the parser.

Usage:
    python tools/capture_imu.py                     # auto-find bonded device
    python tools/capture_imu.py AA:BB:CC:DD:EE:FF   # specific address
"""
import asyncio
import os
import struct
import sys
import time

from bleak import BleakClient
from bleak.backends.bluezdbus.manager import get_global_bluez_manager
from bleak.backends.device import BLEDevice

COMMAND = "0000fff1-0000-1000-8000-00805f9b34fb"
IMU_CHAR = "0000fff5-0000-1000-8000-00805f9b34fb"

# IMU stream commands
ENABLE_GYRO = bytes([0x07, 0x02, 0x01])
DISABLE_GYRO = bytes([0x07, 0x02, 0x00])
ENABLE_ACC = bytes([0x07, 0x03, 0x01])
DISABLE_ACC = bytes([0x07, 0x03, 0x00])
ENABLE_QUATERNION = bytes([0x07, 0x01, 0x01])
DISABLE_QUATERNION = bytes([0x07, 0x01, 0x00])


def decode_signed16_le(data: bytes) -> list[int]:
    """Decode bytes as signed 16-bit little-endian pairs."""
    values = []
    for i in range(0, len(data) - 1, 2):
        val = struct.unpack_from("<h", data, i)[0]
        values.append(val)
    return values


def hexdump(data: bytes) -> str:
    return " ".join(f"{b:02x}" for b in data)


async def find_bonded_device(name_filter: str = "mudra") -> BLEDevice | None:
    """Find a bonded Mudra device via BlueZ D-Bus (no scanning needed)."""
    os.environ.setdefault("DBUS_SYSTEM_BUS_ADDRESS", "unix:path=/run/dbus/system_bus_socket")
    manager = await get_global_bluez_manager()

    for path, all_props in manager._properties.items():
        if "org.bluez.Device1" in all_props:
            props = all_props["org.bluez.Device1"]
            name = props.get("Name", "")
            if name and name_filter in name.lower():
                return BLEDevice(
                    address=props.get("Address", ""),
                    name=name,
                    details={"path": path, "props": props},
                    rssi=props.get("RSSI", -50),
                )
    return None


async def capture_stream(
    client: BleakClient,
    stream_name: str,
    enable_cmd: bytes,
    disable_cmd: bytes,
    duration: float = 5.0,
):
    """Enable a stream, capture packets for duration, then disable."""
    packets: list[tuple[float, bytes]] = []
    start_time = time.monotonic()

    def on_imu(_sender, data: bytearray):
        elapsed = time.monotonic() - start_time
        packets.append((elapsed, bytes(data)))

    await client.start_notify(IMU_CHAR, on_imu)
    await client.write_gatt_char(COMMAND, enable_cmd)
    print(f"\n{'='*60}")
    print(f"  {stream_name} - capturing {duration}s...")
    print(f"{'='*60}")

    await asyncio.sleep(duration)

    await client.write_gatt_char(COMMAND, disable_cmd)
    await client.stop_notify(IMU_CHAR)
    await asyncio.sleep(0.3)

    if not packets:
        print(f"  No packets received for {stream_name}")
        return

    print(f"  Captured {len(packets)} packets")
    print(f"  Packet sizes: {sorted(set(len(p[1]) for p in packets))}")

    # Show first few raw packets
    for i, (t, data) in enumerate(packets[:5]):
        print(f"\n  [{i}] t={t:.3f}s  len={len(data)}")
        print(f"      hex: {hexdump(data)}")
        decoded = decode_signed16_le(data)
        print(f"      s16: {decoded}")

    # Summary statistics for all packets
    if packets:
        all_decoded = [decode_signed16_le(p[1]) for p in packets]
        n_values = len(all_decoded[0]) if all_decoded else 0
        print(f"\n  --- Summary ({len(packets)} packets, {n_values} values each) ---")
        for axis_idx in range(n_values):
            axis_values = [d[axis_idx] for d in all_decoded if axis_idx < len(d)]
            if axis_values:
                print(
                    f"    axis[{axis_idx}]: "
                    f"min={min(axis_values):7d}  "
                    f"max={max(axis_values):7d}  "
                    f"mean={sum(axis_values)/len(axis_values):8.1f}"
                )


async def main():
    address = sys.argv[1] if len(sys.argv) > 1 else None

    if address:
        device = BLEDevice(address=address, name="mudra", details={}, rssi=-50)
    else:
        print("Searching for bonded Mudra device...")
        device = await find_bonded_device()
        if not device:
            print("No bonded Mudra device found. Pass address as argument.")
            return

    print(f"Connecting to {device.name} ({device.address})...")
    async with BleakClient(device, timeout=30) as client:
        print(f"Connected! MTU: {client.mtu_size}")

        # Capture each stream independently
        await capture_stream(client, "GYROSCOPE", ENABLE_GYRO, DISABLE_GYRO)
        await asyncio.sleep(1)

        await capture_stream(client, "ACCELEROMETER", ENABLE_ACC, DISABLE_ACC)
        await asyncio.sleep(1)

        await capture_stream(client, "QUATERNION", ENABLE_QUATERNION, DISABLE_QUATERNION)
        await asyncio.sleep(1)

        # Enable both accel + gyro together
        packets: list[tuple[float, bytes]] = []
        start_time = time.monotonic()

        def on_combined(_sender, data: bytearray):
            elapsed = time.monotonic() - start_time
            packets.append((elapsed, bytes(data)))

        await client.start_notify(IMU_CHAR, on_combined)
        await client.write_gatt_char(COMMAND, ENABLE_ACC)
        await asyncio.sleep(0.1)
        await client.write_gatt_char(COMMAND, ENABLE_GYRO)

        print(f"\n{'='*60}")
        print(f"  ACCEL + GYRO COMBINED - capturing 5s...")
        print(f"{'='*60}")

        await asyncio.sleep(5)

        await client.write_gatt_char(COMMAND, DISABLE_ACC)
        await client.write_gatt_char(COMMAND, DISABLE_GYRO)
        await client.stop_notify(IMU_CHAR)

        if packets:
            print(f"  Captured {len(packets)} packets")
            print(f"  Packet sizes: {sorted(set(len(p[1]) for p in packets))}")
            for i, (t, data) in enumerate(packets[:5]):
                print(f"\n  [{i}] t={t:.3f}s  len={len(data)}")
                print(f"      hex: {hexdump(data)}")
                decoded = decode_signed16_le(data)
                print(f"      s16: {decoded}")

                # Candidate decode: first 6 = accel xyz, next 6 = gyro xyz
                if len(decoded) >= 6:
                    print(f"      candidate acc(xyz): {decoded[0]:7d} {decoded[1]:7d} {decoded[2]:7d}")
                if len(decoded) >= 6:
                    gyro_start = 3 if len(decoded) >= 6 else 0
                    print(f"      candidate gyro(xyz): {decoded[gyro_start]:7d} {decoded[gyro_start+1]:7d} {decoded[gyro_start+2]:7d}")

    print("\nDone. Use the packet sizes and decoded values above to determine the IMU format.")


if __name__ == "__main__":
    asyncio.run(main())
