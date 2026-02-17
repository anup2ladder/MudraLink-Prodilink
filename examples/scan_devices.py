"""Scan for Mudra Link devices and print their info."""
import asyncio
from prodilink.ble import BleConnection


async def main():
    print("Scanning for Mudra Link devices (10 seconds)...")
    devices = await BleConnection.scan(timeout=10.0)

    if not devices:
        print("No devices found. Make sure your Mudra Link is powered on.")
        return

    print(f"\nFound {len(devices)} device(s):")
    for d in devices:
        print(f"  {d.name} ({d.address})")


if __name__ == "__main__":
    asyncio.run(main())
