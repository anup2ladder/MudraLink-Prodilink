"""Stream raw SNC and IMU data from Mudra Link.

Useful for analyzing the raw sensor data format when the device arrives.
"""
import asyncio
from prodilink import MudraLink


async def main():
    print("Scanning for Mudra Link...")
    device = await MudraLink.discover()
    await device.connect()
    print(f"Connected to {device.name} (FW: {device.firmware_version})")
    print("Enabling SNC + IMU streams...\n")

    await device.enable_snc()
    await device.enable_imu_acc()
    await device.enable_imu_gyro()

    snc_count = 0
    imu_count = 0

    @device.on_raw_snc
    def on_snc(data):
        nonlocal snc_count
        snc_count += 1
        if snc_count <= 10 or snc_count % 100 == 0:
            print(f"  SNC #{snc_count} [{len(data)} bytes]: {data[:16].hex(' ')}")

    @device.on_raw_imu
    def on_imu(data):
        nonlocal imu_count
        imu_count += 1
        if imu_count <= 10 or imu_count % 100 == 0:
            print(f"  IMU #{imu_count} [{len(data)} bytes]: {data[:16].hex(' ')}")

    print("Streaming raw data (Ctrl+C to stop)...")
    try:
        await device.stream()
    except KeyboardInterrupt:
        print(f"\n\nTotal: {snc_count} SNC packets, {imu_count} IMU packets")
        await device.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
