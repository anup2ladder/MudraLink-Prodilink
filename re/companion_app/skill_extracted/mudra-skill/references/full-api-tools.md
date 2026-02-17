# Full Mudra Companion API Tools

Source of truth: `references/agent_protocol.live.v2.json`

## Endpoint

- WebSocket: `ws://127.0.0.1:8766`

## Commands (full set)

- `subscribe` `{ "command": "subscribe", "signal": "<signal>" }`
- `unsubscribe` `{ "command": "unsubscribe", "signal": "<signal>" }`
- `get_subscriptions` `{ "command": "get_subscriptions" }`
- `enable` `{ "command": "enable", "feature": "<feature>" }`
- `disable` `{ "command": "disable", "feature": "<feature>" }`
- `get_status` `{ "command": "get_status" }`
- `get_docs` `{ "command": "get_docs" }`
- `trigger_gesture` `{ "command": "trigger_gesture", "data": { "type": "tap" } }`

## Signals

- `gesture`
- `pressure`
- `button`
- `navigation`
- `imu_acc`
- `imu_gyro`
- `snc`
- `battery`

## Critical protocol rules

- Send one command per signal.
- Use `signal` (singular), never `signals`.
- Do not combine incompatible streams:
  - `navigation + imu_acc`
  - `navigation + imu_gyro`
