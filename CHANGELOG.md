# Changelog

## 0.3.0 (2026-03-16)

Major production-readiness release. Full protocol reverse engineering from Mudra SDKs (Android + Python).

### Added
- Exception hierarchy: `ProdiLinkError`, `DeviceNotFoundError`, `NotConnectedError`, `CommandError`, `CommandTimeoutError`, `InvalidParameterError`, `ConnectionError`, `ConnectionTimeoutError`
- 12 new protocol enums from Android SDK: `HandType`, `BandMode`, `MapperMode`, `ScrollDirection`, `SampleType`, `FirmwareTarget`, `DeviceMode`, `SecondDeviceType`, `ConnectionState`, `AirMouseButton`, `MessageType`
- `BatteryInformation` dataclass with 15 fields parsed from MESSAGE characteristic (voltage, capacity, current, cycles, age, PMIC registers)
- MESSAGE characteristic handler: battery info, air mouse calibration, secondary device events
- 10 new `CommandBuilder` methods: `set_sample_type`, `set_object_scale`, `set_button_command`, secondary device management, `enter_shipping_mode`, `request_battery_info`, `get_scroll_direction`
- Context manager support: `async with await MudraLink.discover() as device:`
- Parameter validation on all configuration methods (raises `InvalidParameterError`)
- BLE read/write timeouts (default 10s, raises `ConnectionTimeoutError`)
- `ConnectionState` property on BLE connection
- Secondary device management: `get_secondary_devices()`, `pair_secondary_device()`, `unpair_secondary_device()`, `change_secondary_device()`
- `DataRecorder` for pure-Python sensor data recording with JSON export
- `RecordingDataType` enum (23 sensor data types matching official SDK)
- `enter_dfu_mode()` for Nordic DFU bootloader entry
- CLI: `__main__.py` entry point (`python -m prodilink`)
- CLI: proper `ProdiLinkError` exception handling
- Web UI: battery health panel, advanced controls (recenter IMU, reset air mouse, sample type, shipping mode), secondary device management, sync-to-device button
- GitHub Actions CI testing Python 3.10-3.13
- `py.typed` marker for PEP 561
- Comprehensive README with API reference, architecture overview, examples

### Changed
- Default reconnect attempts: 0 -> 3
- Default reconnect delay: 2.0s -> 3.0s
- `discover()` raises `DeviceNotFoundError` instead of `RuntimeError`
- BLE read/write raise `NotConnectedError` instead of `RuntimeError`
- Version bumped to 0.3.0
- Public API exports grew from 11 to 32

### Fixed
- Battery voltage parsed as unsigned (was signed, producing negative values)
- `0x94` command ack handled silently (was logging "Unknown notification")
- CLI `scan`/`info` commands produced no output (missing `__main__` entry point)

## 0.2.0

Initial release with core BLE protocol, gesture/pressure/navigation support, HID mapper, WebSocket server, and web dashboard.
