"""Enumerate all GATT services and characteristics on a Mudra Link device.

Run this when the device arrives to validate our protocol knowledge
and discover any undocumented services/characteristics.
"""
import asyncio
from bleak import BleakScanner, BleakClient
from prodilink.protocol import Service, Characteristic

KNOWN_SERVICES = {v for k, v in vars(Service).items() if not k.startswith("_")}
KNOWN_CHARS = {v for k, v in vars(Characteristic).items() if not k.startswith("_")}


async def main():
    print("Scanning for Mudra devices (10 seconds)...")
    devices = []
    seen = set()

    def callback(device, _):
        if device.name and "mudra" in device.name.lower():
            if device.address not in seen:
                seen.add(device.address)
                devices.append(device)

    scanner = BleakScanner(detection_callback=callback)
    await scanner.start()
    await asyncio.sleep(10)
    await scanner.stop()

    if not devices:
        print("No Mudra devices found.")
        return

    device = devices[0]
    print(f"\nConnecting to {device.name} ({device.address})...")

    async with BleakClient(device) as client:
        print(f"Connected. MTU: {client.mtu_size}")
        print(f"Enumerating services...\n")

        for service in client.services:
            known = "KNOWN" if service.uuid in KNOWN_SERVICES else "NEW"
            print(f"[{known}] Service: {service.uuid}")
            print(f"  Description: {service.description}")

            for char in service.characteristics:
                known_c = "KNOWN" if char.uuid in KNOWN_CHARS else "NEW"
                print(f"  [{known_c}] Characteristic: {char.uuid}")
                print(f"    Properties: {', '.join(char.properties)}")

                if "read" in char.properties:
                    try:
                        value = await client.read_gatt_char(char.uuid)
                        # Try UTF-8, fall back to hex
                        try:
                            text = value.decode("utf-8")
                            print(f"    Value: {text!r}")
                        except UnicodeDecodeError:
                            print(f"    Value (hex): {value.hex(' ')}")
                    except Exception as e:
                        print(f"    Read error: {e}")

                for desc in char.descriptors:
                    print(f"    Descriptor: {desc.uuid}")

            print()


if __name__ == "__main__":
    asyncio.run(main())
