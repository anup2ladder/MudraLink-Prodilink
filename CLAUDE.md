# Prodilink

Open-source Python library for the Mudra Link wristband. Full device control over BLE, no proprietary software required.

## Tech Stack
- Python 3.10+, async-first
- bleak for BLE communication
- pytest + pytest-asyncio for tests

## Architecture
- `prodilink/protocol.py` - BLE UUIDs, enums, packet parsers
- `prodilink/commands.py` - Firmware command byte table and builder
- `prodilink/status.py` - Device status parser
- `prodilink/ble.py` - Low-level BLE connection management
- `prodilink/device.py` - High-level MudraLink API

## Conventions
- All BLE operations are async
- Firmware command bytes extracted from native binary (see re/firmware_commands.py)
- Protocol reference: re/protocol/PROTOCOL_REFERENCE.md
- Tests in tests/ directory, run with: pytest tests/ -v
