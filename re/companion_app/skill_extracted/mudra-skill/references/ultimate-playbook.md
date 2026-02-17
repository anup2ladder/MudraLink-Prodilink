# Ultimate Playbook

Use this playbook to produce high-quality Mudra experiences reliably.

## 1) Flow

1. understand request
2. propose 2-3 sentence concept
3. build
4. test in 2-3 lines

Don't run through a fixed question list. Infer intent from context, fill gaps with smart defaults, and only ask when there's genuine ambiguity (e.g., navigation vs IMU conflict).

## 2) Signal Mapping

- `gesture`: taps/twists/discrete actions
- `button`: press/hold/release state actions
- `pressure`: continuous analog values
- `navigation`: directional deltas/cursor movement
- `imu_acc + imu_gyro`: tilt/orientation/rotation
- `snc`: muscle/biometric channel

Use infer-first mapping from `references/signal-inference.md` and avoid asking signal questions when intent is already clear.

## 3) Compatibility

Never combine:
- `navigation` with `imu_acc`
- `navigation` with `imu_gyro`

## 4) Build Contract

Always include:
- WebSocket connect to `ws://127.0.0.1:8766`
- one subscribe command per signal with `signal` key
- full command helpers for:
  - `subscribe` / `unsubscribe`
  - `get_subscriptions`
  - `enable` / `disable`
  - `get_status`
  - `get_docs`
  - `trigger_gesture`
- `connection_status` UI handling
- signal handlers for selected streams
- no-device simulation (`trigger_gesture`)
- fallback keyboard/mouse/touch controls
- Mudra badge and dark theme unless user overrides

## 5) Interaction Quality Rules

Always specify:
- interaction loop (1-3 seconds)
- immediate feedback for each action
- motion system (spring/easing-out, no hard cuts)
- depth/parallax expectations
- state-driven UI (`idle`, `active`, `success`, `error`)
- performance goals (smooth updates, non-blocking input)

Required quality line:
- `Prioritize feel, responsiveness, and visual feedback over feature completeness.`

## 6) Testing Checklist

- Companion reachable and connected
- subscriptions active and receiving data
- primary interaction works on real input
- simulation works without device
- disconnection state is clear and recoverable
