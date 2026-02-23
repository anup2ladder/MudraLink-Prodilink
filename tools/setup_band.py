"""Mudra Band setup and signal verification tool.

Connects to the band, configures hand orientation, enables SNC briefly
to verify electrode contact, and displays device status.
"""
import asyncio
import sys
import time
from bleak import BleakClient, BleakScanner

# Mudra UUIDs
COMMAND_CHAR = "0000fff1-0000-1000-8000-00805f9b34fb"
SNC_CHAR = "0000fff4-0000-1000-8000-00805f9b34fb"
BATTERY_CHAR = "00002a19-0000-1000-8000-00805f9b34fb"
FW_VERSION_CHAR = "00002a26-0000-1000-8000-00805f9b34fb"
SERIAL_CHAR = "00002a25-0000-1000-8000-00805f9b34fb"
MANUFACTURER_CHAR = "00002a29-0000-1000-8000-00805f9b34fb"
MODEL_CHAR = "00002a24-0000-1000-8000-00805f9b34fb"

# Commands (from our extracted byte table)
CMD_SET_HAND_LEFT = bytes([0x14, 0x00])
CMD_SET_HAND_RIGHT = bytes([0x14, 0x01])
CMD_ENABLE_SNC = bytes([0x06, 0x00, 0x01])
CMD_DISABLE_SNC = bytes([0x06, 0x00, 0x00])
CMD_GET_STATUS = bytes([0x75, 0x01])
CMD_GET_AIRMOUSE_STATUS = bytes([0x75, 0x02])


def print_header(text):
    print(f"\n{'=' * 50}")
    print(f"  {text}")
    print(f"{'=' * 50}")


async def main():
    # --- Find device ---
    print_header("SCANNING FOR MUDRA BAND")
    print("Scanning for 10 seconds...")

    device = None
    devices = await BleakScanner.discover(timeout=10, return_adv=True)
    for addr, (dev, adv) in devices.items():
        if dev.name and "mudra" in dev.name.lower():
            device = dev
            break

    if not device:
        print("No Mudra device found. Make sure it's powered on and not connected to another device.")
        return

    print(f"Found: {device.name} ({device.address})")

    # --- Connect ---
    print_header("CONNECTING")
    async with BleakClient(device.address, timeout=30) as client:
        print(f"Connected! MTU: {client.mtu_size}")

        # --- Read device info ---
        print_header("DEVICE INFO")
        try:
            battery = await client.read_gatt_char(BATTERY_CHAR)
            print(f"  Battery:      {battery[0]}%")
        except Exception:
            print("  Battery:      (read failed)")

        try:
            fw = await client.read_gatt_char(FW_VERSION_CHAR)
            print(f"  Firmware:     {fw.decode('utf-8')}")
        except Exception:
            print("  Firmware:     (read failed)")

        try:
            model = await client.read_gatt_char(MODEL_CHAR)
            print(f"  Model:        {model.decode('utf-8')}")
        except Exception:
            print("  Model:        (read failed)")

        try:
            mfr = await client.read_gatt_char(MANUFACTURER_CHAR)
            print(f"  Manufacturer: {mfr.decode('utf-8')}")
        except Exception:
            print("  Manufacturer: (read failed)")

        try:
            serial = await client.read_gatt_char(SERIAL_CHAR)
            print(f"  Serial:       {serial.decode('utf-8')}")
        except Exception:
            print("  Serial:       (read failed)")

        # --- Set hand ---
        print_header("HAND SETUP")
        print("Which hand are you wearing the band on?")
        print("  1) Left hand")
        print("  2) Right hand")

        choice = input("\nEnter 1 or 2: ").strip()
        if choice == "1":
            hand_cmd = CMD_SET_HAND_LEFT
            hand_name = "LEFT"
        elif choice == "2":
            hand_cmd = CMD_SET_HAND_RIGHT
            hand_name = "RIGHT"
        else:
            print("Invalid choice, defaulting to right hand.")
            hand_cmd = CMD_SET_HAND_RIGHT
            hand_name = "RIGHT"

        await client.write_gatt_char(COMMAND_CHAR, hand_cmd)
        print(f"  Hand set to: {hand_name}")

        # --- Request device status ---
        print_header("DEVICE STATUS")

        status_data = []

        def on_command_notify(_sender, data: bytearray):
            status_data.append(bytes(data))

        await client.start_notify(COMMAND_CHAR, on_command_notify)

        # Request general status
        await client.write_gatt_char(COMMAND_CHAR, CMD_GET_STATUS)
        await asyncio.sleep(0.5)

        # Request air mouse status
        await client.write_gatt_char(COMMAND_CHAR, CMD_GET_AIRMOUSE_STATUS)
        await asyncio.sleep(0.5)

        for pkt in status_data:
            if len(pkt) > 1 and pkt[0] == 0x01:
                print("  General Status received:")
                hand_val = pkt[9] if len(pkt) > 9 else -1
                snc_on = pkt[19] if len(pkt) > 19 else -1
                gesture_on = pkt[13] if len(pkt) > 13 else -1
                print(f"    Hand:     {'left' if hand_val == 1 else 'right'}")
                print(f"    SNC:      {'enabled' if snc_on else 'disabled'}")
                print(f"    Gesture:  {'enabled' if gesture_on else 'disabled'}")
            elif len(pkt) > 1 and pkt[0] == 0x02:
                print("  Air Mouse Status received:")
                band_mode = pkt[17] if len(pkt) > 17 else -1
                print(f"    Band mode: {band_mode}")
                print(f"    Raw: {pkt.hex(' ')}")

        status_data.clear()

        # --- SNC signal check ---
        print_header("ELECTRODE SIGNAL CHECK")
        print("Enabling SNC for 5 seconds to verify electrode contact...")
        print("You should see varying values if the band is positioned correctly.\n")

        snc_packets = []

        def on_snc_notify(_sender, data: bytearray):
            snc_packets.append((time.time(), bytes(data)))

        await client.start_notify(SNC_CHAR, on_snc_notify)
        await client.write_gatt_char(COMMAND_CHAR, CMD_ENABLE_SNC)

        # Collect for 5 seconds, printing live
        start = time.time()
        last_print = 0
        while time.time() - start < 5.0:
            await asyncio.sleep(0.1)
            if snc_packets and time.time() - last_print > 0.5:
                latest = snc_packets[-1][1]
                # Show raw hex and packet count
                print(f"  [{len(snc_packets):4d} packets]  {latest.hex(' ')[:60]}...")
                last_print = time.time()

        # Disable SNC
        await client.write_gatt_char(COMMAND_CHAR, CMD_DISABLE_SNC)
        await client.stop_notify(SNC_CHAR)
        await asyncio.sleep(0.2)

        # --- Analyze signal ---
        print_header("SIGNAL ANALYSIS")
        total = len(snc_packets)
        print(f"  Total SNC packets received: {total}")

        if total == 0:
            print("\n  NO SIGNAL - Electrodes may not have skin contact.")
            print("  Tips:")
            print("    - Wear band on inner wrist (where you'd check your pulse)")
            print("    - Tighten until snug (electrodes need firm skin contact)")
            print("    - Make sure skin is clean and dry")
        elif total < 20:
            print(f"\n  WEAK SIGNAL - Only {total} packets in 5 seconds.")
            print("  Try adjusting the band position and tightness.")
        else:
            rate = total / 5.0
            print(f"  Sample rate: ~{rate:.0f} packets/sec")

            # Check for variation (not just zeros)
            all_same = len(set(p[1] for p in snc_packets)) < 3
            if all_same:
                print("\n  WARNING: Signal shows no variation.")
                print("  The electrodes may not have proper contact.")
            else:
                unique = len(set(p[1] for p in snc_packets))
                print(f"  Unique packets: {unique}/{total}")
                print(f"\n  GOOD SIGNAL - Electrodes have contact!")

        print_header("SETUP COMPLETE")
        print(f"  Device: {device.name}")
        print(f"  Hand:   {hand_name}")
        print(f"  Status: {'READY' if total > 20 else 'CHECK POSITIONING'}")
        print()


if __name__ == "__main__":
    asyncio.run(main())
