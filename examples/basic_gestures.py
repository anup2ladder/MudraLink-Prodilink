"""Connect to Mudra Link and print gestures, pressure, and button events."""
import asyncio
from prodilink import MudraLink


async def main():
    print("Scanning for Mudra Link...")
    device = await MudraLink.discover()
    print(f"Found: {device.name} ({device.address})")

    await device.connect()
    print(f"Connected! Battery: {device.battery_level}%")
    print(f"Firmware: {device.firmware_version}")
    print("Listening for gestures (Ctrl+C to stop)...\n")

    await device.enable_gestures()
    await device.enable_pressure()

    @device.on_gesture
    def on_gesture(gesture):
        print(f"  Gesture: {gesture.name}")

    @device.on_pressure
    def on_pressure(value):
        bar = "█" * int(value * 20)
        print(f"  Pressure: {value:.0%} {bar}")

    @device.on_button
    def on_button(state):
        print(f"  Button: {state}")

    @device.on_disconnect
    def on_disconnect():
        print("\nDevice disconnected.")

    try:
        await device.stream()
    except KeyboardInterrupt:
        await device.disconnect()
        print("\nDisconnected.")


if __name__ == "__main__":
    asyncio.run(main())
