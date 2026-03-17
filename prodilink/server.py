"""WebSocket server bridge for Prodilink.

Connects a web browser to a Mudra Link device via WebSocket.
All device events are broadcast as JSON to connected clients.
Client commands are dispatched to the MudraLink API.
"""
from __future__ import annotations
import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

from websockets import serve
from websockets.http11 import Response
from websockets.datastructures import Headers

from .device import MudraLink
from .ble import BleConnection
from .protocol import GestureType, NavigationDirection, IMUSample
from .bindings import GestureBinding, BindingConfig
from .executor import BindingExecutor

logger = logging.getLogger("prodilink.server")

WEB_DIR = Path(__file__).parent / "web"


class ProdiServer:
    """WebSocket bridge between browser clients and MudraLink device."""

    FEATURE_MAP = {
        "gestures": ("enable_gestures", "disable_gestures"),
        "pressure": ("enable_pressure", "disable_pressure"),
        "navigation": ("enable_navigation", "disable_navigation"),
        "snc": ("enable_snc", "disable_snc"),
        "imu_gyro": ("enable_imu_gyro", "disable_imu_gyro"),
        "imu_acc": ("enable_imu_acc", "disable_imu_acc"),
        "imu_quaternion": ("enable_imu_quaternion", "disable_imu_quaternion"),
        "air_touch": ("enable_air_touch", "disable_air_touch"),
        "pinch_pressure": ("enable_pinch_pressure", "disable_pinch_pressure"),
    }

    SET_MAP = {
        "hand": "set_hand",
        "band_mode": "set_band_mode",
        "mapper_mode": "set_mapper_mode",
        "hid_frequency": "set_hid_frequency",
        "scroll_speed": "set_scroll_speed",
        "scroll_direction": "set_scroll_direction",
    }

    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.device: Optional[MudraLink] = None
        self.clients: set = set()
        self._config_path = Path(__file__).parent / "gesture_config.json"
        self.binding_config = BindingConfig.load(self._config_path)
        self.executor = BindingExecutor(self.binding_config)
        self._html_cache: Optional[bytes] = None
        self._scan_cache: dict = {}  # address -> BLEDevice from last scan

    def _serve_html(self, connection, request):
        """Serve index.html for HTTP GET requests (non-WebSocket)."""
        if request.headers.get("Upgrade", "").lower() == "websocket":
            return None  # Let websockets handle the upgrade
        if request.path in ("/", "/index.html"):
            if self._html_cache is None:
                html_path = WEB_DIR / "index.html"
                self._html_cache = html_path.read_bytes()
            headers = Headers()
            headers["Content-Type"] = "text/html; charset=utf-8"
            headers["Content-Length"] = str(len(self._html_cache))
            return Response(200, "OK", headers, self._html_cache)
        headers = Headers()
        headers["Content-Type"] = "text/plain"
        body = b"Not Found"
        headers["Content-Length"] = str(len(body))
        return Response(404, "Not Found", headers, body)

    def _parse_message(self, raw: str) -> Optional[dict]:
        """Parse and validate a JSON message from a client."""
        try:
            msg = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None
        if not isinstance(msg, dict) or "type" not in msg:
            return None
        return msg

    async def broadcast(self, message: dict) -> None:
        """Send a JSON message to all connected WebSocket clients."""
        if not self.clients:
            return
        data = json.dumps(message)
        dead = set()
        for ws in self.clients:
            try:
                await ws.send(data)
            except Exception:
                dead.add(ws)
        self.clients -= dead

    def _register_device_callbacks(self) -> None:
        """Wire all MudraLink callbacks to WebSocket broadcasts."""
        d = self.device
        import time
        _last_pressure_t = [0.0]  # mutable for closure

        @d.on_gesture
        def on_gesture(gesture):
            name = gesture.name if isinstance(gesture, GestureType) else str(gesture)
            asyncio.create_task(self.broadcast({"type": "gesture", "value": name}))
            asyncio.create_task(self.executor.execute(gesture))

        @d.on_pressure
        def on_pressure(value):
            now = time.monotonic()
            if now - _last_pressure_t[0] < 0.1:  # Throttle to ~10Hz
                return
            _last_pressure_t[0] = now
            asyncio.create_task(self.broadcast({"type": "pressure", "value": round(value, 3)}))

        @d.on_button
        def on_button(state):
            asyncio.create_task(self.broadcast({"type": "button", "value": state}))

        @d.on_nav_delta
        def on_nav_delta(dx, dy):
            asyncio.create_task(self.broadcast({"type": "nav_delta", "dx": dx, "dy": dy}))

        @d.on_nav_direction
        def on_nav_direction(direction):
            name = direction.name if isinstance(direction, NavigationDirection) else str(direction)
            asyncio.create_task(self.broadcast({"type": "nav_direction", "value": name}))

        @d.on_battery_changed
        def on_battery(level):
            asyncio.create_task(self.broadcast({"type": "battery", "value": level}))

        @d.on_charging_changed
        def on_charging(state):
            asyncio.create_task(self.broadcast({"type": "charging", "value": state}))

        @d.on_imu
        def on_imu(sample: IMUSample):
            asyncio.create_task(self.broadcast({
                "type": "imu",
                "ax": sample.ax, "ay": sample.ay, "az": sample.az,
                "gx": sample.gx, "gy": sample.gy, "gz": sample.gz,
            }))

        @d.on_raw_snc
        def on_snc(data):
            asyncio.create_task(self.broadcast({"type": "snc", "hex": data.hex()}))

        @d.on_mapper_data
        def on_mapper(data):
            asyncio.create_task(self.broadcast({"type": "mapper_data", "hex": data.hex()}))

        @d.on_feature_state
        def on_feature_state(group, sub, enabled):
            asyncio.create_task(self.broadcast({
                "type": "feature_state",
                "group": group,
                "sub": sub,
                "enabled": enabled,
            }))

        @d.on_battery_info
        def on_battery_info(info):
            if info is not None:
                asyncio.create_task(self.broadcast({"type": "battery_info", "data": info.to_dict()}))

        @d.on_air_mouse_calibration
        def on_air_mouse_calibration():
            asyncio.create_task(self.broadcast({"type": "air_mouse_calibration_finished"}))

        @d.on_secondary_device
        def on_secondary_device(event_type, payload):
            asyncio.create_task(self.broadcast({
                "type": "secondary_device",
                "event": event_type,
                "payload": str(payload) if payload is not None else None,
            }))

        @d.on_disconnect
        def on_disconnect():
            self.device = None
            self.executor.set_device(None)
            asyncio.create_task(self.broadcast({"type": "disconnected"}))

    async def _handle_command(self, msg: dict) -> dict:
        """Process a single client command and return a response."""
        cmd = msg["type"]

        if cmd == "scan":
            devices = await BleConnection.discover(timeout=10.0)
            self._scan_cache = {d.address: d for d in devices}
            results = [{"name": d.name or "Unknown", "address": d.address} for d in devices]
            return {"type": "scan_results", "devices": results}

        if cmd == "connect":
            if self.device and self.device.is_connected:
                return {"type": "error", "message": "Already connected"}
            try:
                address = msg.get("address")
                if address and address in self._scan_cache:
                    # Use cached BLEDevice with proper D-Bus details
                    self.device = MudraLink(self._scan_cache[address])
                elif address:
                    # Look up via bonded devices / scan for proper D-Bus path
                    # (from_address fails for bonded random-address devices)
                    found = await BleConnection.discover(timeout=5.0)
                    match = next((d for d in found if d.address == address), None)
                    if match:
                        self.device = MudraLink(match)
                    else:
                        self.device = MudraLink.from_address(address)
                else:
                    self.device = await MudraLink.discover()
                await self.device.connect()
                self._register_device_callbacks()
                self.executor.set_device(self.device)
                await self.device.refresh_status()
                await asyncio.sleep(0.3)
                # Auto-enable core features so data flows immediately
                await self.device.enable_gestures()
                await self.device.enable_pressure()
                await self.device.enable_navigation()
                await asyncio.sleep(0.2)
                await self.device.refresh_status()
                await asyncio.sleep(0.3)
                return {"type": "connected", "info": self.device.info_dict()}
            except Exception as e:
                self.device = None
                return {"type": "error", "message": str(e)}

        if cmd == "disconnect":
            if self.device and self.device.is_connected:
                await self.device.disconnect()
            self.device = None
            return {"type": "disconnected"}

        # All commands below require a connected device
        if not self.device or not self.device.is_connected:
            return {"type": "error", "message": "Not connected"}

        if cmd == "enable":
            feature = msg.get("feature", "")
            if feature in self.FEATURE_MAP:
                method_name = self.FEATURE_MAP[feature][0]
                await getattr(self.device, method_name)()
                return {"type": "ok", "action": f"enabled {feature}"}
            return {"type": "error", "message": f"Unknown feature: {feature}"}

        if cmd == "disable":
            feature = msg.get("feature", "")
            if feature in self.FEATURE_MAP:
                method_name = self.FEATURE_MAP[feature][1]
                await getattr(self.device, method_name)()
                return {"type": "ok", "action": f"disabled {feature}"}
            return {"type": "error", "message": f"Unknown feature: {feature}"}

        if cmd == "set":
            key = msg.get("key", "")
            value = msg.get("value")
            if key == "air_mouse_speed" and isinstance(value, list) and len(value) == 2:
                await self.device.set_air_mouse_speed(value[0], value[1])
                return {"type": "ok", "action": f"set {key}"}
            if key in self.SET_MAP:
                await getattr(self.device, self.SET_MAP[key])(value)
                return {"type": "ok", "action": f"set {key}"}
            return {"type": "error", "message": f"Unknown setting: {key}"}

        if cmd == "refresh_status":
            await self.device.refresh_status()
            await asyncio.sleep(0.3)
            return {"type": "status", "data": self.device.info_dict()}

        if cmd == "get":
            key = msg.get("key", "")
            if key == "hid_mapper":
                mode = msg.get("mode", "mouse")
                try:
                    data = await self.device.get_hid_mapper(mode)
                    return {"type": "mapper_data", "hex": data.hex()}
                except TimeoutError:
                    return {"type": "error", "message": "Mapper data timeout"}
            return {"type": "error", "message": f"Unknown key: {key}"}

        if cmd == "set_hid_mapping":
            hex_data = msg.get("data", "")
            try:
                data = bytes.fromhex(hex_data)
                await self.device.set_hid_mapping(data)
                return {"type": "ok", "action": "set_hid_mapping"}
            except ValueError:
                return {"type": "error", "message": "Invalid hex data"}

        if cmd == "enable_gesture_to_hid":
            await self.device.enable_gesture_to_hid()
            return {"type": "ok", "action": "enable_gesture_to_hid"}

        if cmd == "disable_gesture_to_hid":
            await self.device.disable_gesture_to_hid()
            return {"type": "ok", "action": "disable_gesture_to_hid"}

        if cmd == "enable_nav_to_hid":
            await self.device.enable_nav_to_hid()
            return {"type": "ok", "action": "enable_nav_to_hid"}

        if cmd == "disable_nav_to_hid":
            await self.device.disable_nav_to_hid()
            return {"type": "ok", "action": "disable_nav_to_hid"}

        if cmd == "set_gesture_binding":
            gesture = msg.get("gesture", "")
            action = msg.get("action")
            if not action:
                self.binding_config.bindings.pop(gesture, None)
                self.executor.update_config(self.binding_config)
                return {"type": "ok", "action": f"removed binding for {gesture}"}
            binding = GestureBinding(
                gesture=gesture,
                action_type=action.get("action_type", "keystroke"),
                value=action.get("value", ""),
            )
            self.binding_config.bindings[gesture] = binding
            errors = self.binding_config.validate()
            if errors:
                return {"type": "warning", "message": "; ".join(errors),
                        "action": f"set binding for {gesture}"}
            self.executor.update_config(self.binding_config)
            return {"type": "ok", "action": f"set binding for {gesture}"}

        if cmd == "get_gesture_config":
            return {"type": "gesture_config", "config": self.binding_config.to_dict()}

        if cmd == "save_gesture_config":
            self.binding_config.save(self._config_path)
            return {"type": "ok", "action": "saved gesture config"}

        if cmd == "load_gesture_config":
            self.binding_config = BindingConfig.load(self._config_path)
            self.executor.update_config(self.binding_config)
            return {"type": "gesture_config", "config": self.binding_config.to_dict()}

        if cmd == "sync_to_device":
            if not self.device or not self.device.is_connected:
                return {"type": "error", "message": "Not connected"}
            hid_bindings = {
                name: b for name, b in self.binding_config.bindings.items()
                if b.action_type == "hid_key"
            }
            if not hid_bindings:
                return {"type": "error", "message": "No HID bindings to sync"}
            try:
                # Read current mapper blob from device
                raw = await self.device.get_hid_mapper()
                blob = bytearray(raw)

                # Update per-gesture entries (6 bytes each, gesture index * 6)
                for gesture_name, binding in hid_bindings.items():
                    try:
                        gesture = GestureType[gesture_name]
                    except KeyError:
                        continue  # Skip unknown gesture names
                    hid_byte = int(binding.value, 16) if binding.value.startswith("0x") else int(binding.value)
                    offset = gesture.value * 6
                    if offset + 6 <= len(blob):
                        # Set the HID keycode in the first byte of the 6-byte entry
                        blob[offset] = hid_byte & 0xFF

                # Write the full modified blob back
                await self.device.set_hid_mapping(bytes(blob))
                return {"type": "ok", "action": f"synced {len(hid_bindings)} HID binding(s) to device"}
            except TimeoutError:
                return {"type": "error", "message": "Failed to read mapper data from device"}
            except Exception as e:
                return {"type": "error", "message": f"Sync failed: {e}"}

        if cmd == "reset_mapper":
            await self.device.set_mapper_mode("mouse")
            return {"type": "ok", "action": "reset_mapper"}

        if cmd == "recenter_imu":
            await self.device.recenter_imu()
            return {"type": "ok", "action": "recenter_imu"}

        if cmd == "reset_air_mouse":
            await self.device.reset_air_mouse()
            return {"type": "ok", "action": "reset_air_mouse"}

        if cmd == "request_battery_info":
            await self.device.request_battery_info()
            return {"type": "ok", "action": "request_battery_info"}

        if cmd == "get_secondary_devices":
            await self.device.get_secondary_devices()
            return {"type": "ok", "action": "get_secondary_devices"}

        if cmd == "set_sample_type":
            sample_type = msg.get("value", "16bit")
            await self.device.set_sample_type(sample_type)
            return {"type": "ok", "action": f"set_sample_type to {sample_type}"}

        if cmd == "enter_shipping_mode":
            if not msg.get("confirm"):
                return {"type": "error", "message": "Shipping mode requires confirm=true"}
            await self.device.enter_shipping_mode()
            return {"type": "ok", "action": "enter_shipping_mode"}

        return {"type": "error", "message": f"Unknown command: {cmd}"}

    async def _handle_client(self, websocket) -> None:
        """Handle a single WebSocket client connection."""
        self.clients.add(websocket)
        logger.info("Client connected (%d total)", len(self.clients))

        # Send current state if device is connected
        if self.device and self.device.is_connected:
            await websocket.send(json.dumps({
                "type": "connected", "info": self.device.info_dict(),
            }))
        else:
            await websocket.send(json.dumps({"type": "disconnected"}))

        try:
            async for raw in websocket:
                msg = self._parse_message(raw)
                if msg is None:
                    await websocket.send(json.dumps({
                        "type": "error", "message": "Invalid JSON or missing type",
                    }))
                    continue
                try:
                    response = await self._handle_command(msg)
                    await websocket.send(json.dumps(response))
                except Exception as e:
                    logger.exception("Error handling command: %s", msg.get("type"))
                    await websocket.send(json.dumps({
                        "type": "error", "message": str(e),
                    }))
        finally:
            self.clients.discard(websocket)
            logger.info("Client disconnected (%d remaining)", len(self.clients))

    async def run(self) -> None:
        """Start the WebSocket server."""
        logger.info("Starting Prodilink server on ws://%s:%d", self.host, self.port)
        async with serve(
            self._handle_client,
            self.host,
            self.port,
            process_request=self._serve_html,
        ):
            await asyncio.Future()  # Run forever
