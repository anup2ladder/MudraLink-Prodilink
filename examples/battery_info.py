"""Read detailed battery information from the Mudra Link."""
import asyncio
from prodilink import MudraLink


async def main():
    async with await MudraLink.discover() as device:
        await device.request_battery_info()
        await asyncio.sleep(1.0)

        if device.battery_info:
            bi = device.battery_info
            print(f"Battery: {bi.soc}%")
            print(f"Voltage: {bi.voltage:.3f}V")
            print(f"Capacity: {bi.capacity:.1f} / {bi.full_capacity:.1f} mAh")
            print(f"Current: {bi.current:.3f} mA")
            print(f"Cycles: {bi.cycles:.2f}")
            print(f"Age: {bi.age}%")
        else:
            print("No battery info received.")


asyncio.run(main())
