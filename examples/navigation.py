"""Use Mudra Link as an air mouse / navigation controller."""
import asyncio
from prodilink import MudraLink


async def main():
    print("Scanning for Mudra Link...")
    async with await MudraLink.discover() as device:
        print(f"Connected to {device.name}")
        print("Enabling navigation...\n")

        await device.enable_navigation()

        x, y = 0, 0

        @device.on_nav_delta
        def on_delta(dx, dy):
            nonlocal x, y
            x += dx
            y += dy
            print(f"  Position: ({x:+5d}, {y:+5d})  Delta: ({dx:+3d}, {dy:+3d})")

        @device.on_nav_direction
        def on_direction(direction):
            print(f"  Direction: {direction.name}")

        print("Move your hand to generate navigation data (Ctrl+C to stop)...")
        try:
            await device.stream()
        except KeyboardInterrupt:
            print(f"\nFinal position: ({x}, {y})")


if __name__ == "__main__":
    asyncio.run(main())
