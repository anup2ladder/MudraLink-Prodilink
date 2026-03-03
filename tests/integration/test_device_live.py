"""Live device integration tests.

Run with: pytest tests/integration/ --device -v
Requires a powered-on Mudra Link in BLE range.
"""
import asyncio
import pytest
from prodilink import MudraLink, GestureType


@pytest.fixture
async def device():
    """Discover and connect to a real Mudra Link."""
    d = await MudraLink.discover(timeout=15.0)
    await d.connect()
    yield d
    await d.disconnect()


class TestLiveConnection:
    @pytest.mark.asyncio
    async def test_discover_and_connect(self, device):
        assert device.is_connected
        assert device.name
        assert device.address

    @pytest.mark.asyncio
    async def test_device_info_populated(self, device):
        assert device.firmware_version != ""
        assert device.battery_level > 0
        assert device.serial_number > 0

    @pytest.mark.asyncio
    async def test_status_populated(self, device):
        assert device.status.hand in ("left", "right", None)
        assert device.status.band_mode in ("mudra_band", "mudra_link", None)


class TestLiveFeatures:
    @pytest.mark.asyncio
    async def test_enable_disable_gestures(self, device):
        await device.enable_gestures()
        await asyncio.sleep(0.5)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.is_gesture_enabled is True

        await device.disable_gestures()
        await asyncio.sleep(0.5)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.is_gesture_enabled is False

    @pytest.mark.asyncio
    async def test_gesture_callback_fires(self, device):
        received = []

        @device.on_gesture
        def handler(g):
            received.append(g)

        await device.enable_snc()
        await asyncio.sleep(0.2)
        await device.enable_gestures()

        print("\n  >>> Perform a TAP gesture on the device within 10 seconds...")
        await asyncio.sleep(10.0)

        await device.disable_gestures()
        await device.disable_snc()

        assert len(received) > 0, "No gestures received — did you tap the device?"

    @pytest.mark.asyncio
    async def test_set_hand(self, device):
        await device.set_hand("right")
        await asyncio.sleep(0.3)
        await device.refresh_status()
        await asyncio.sleep(0.3)
        assert device.status.hand == "right"
