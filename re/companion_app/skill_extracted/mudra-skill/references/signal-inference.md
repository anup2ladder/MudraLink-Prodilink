# Signal Inference

Use this as the default behavior for intent-to-signal mapping.

## Rule

- Map user intent to signals from context.
- Do not ask signal-selection questions when intent is clear.
- Ask only when there is genuine ambiguity.

## Mapping

- `gesture`: tap, click, trigger, action, button press, drum, hit, select
- `button`: hold, press and hold, drag, push-to-talk, sprint, charge
- `pressure`: slide, volume, size, intensity, throttle, opacity, brush, zoom, analog
- `navigation`: move, up/down, left/right, steer, cursor, pan, scroll, direction, arrow
- `imu_acc + imu_gyro`: tilt, orientation, angle, rotate, 3D, balance, level
- `snc`: muscle, EMG, biometric, fatigue, nerve

## Ambiguity Rule

When concept could map to either `navigation` or `imu_acc + imu_gyro`, ask one clarifying question and recommend the better fit:
- use `navigation` for directional movement/cursor/panning
- use `imu_acc + imu_gyro` for orientation/tilt/rotation

## Compatibility Reminder

Never combine:
- `navigation + imu_acc`
- `navigation + imu_gyro`
