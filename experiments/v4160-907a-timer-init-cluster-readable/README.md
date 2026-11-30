# 0x9008 / 0x907A — init helpers (timer subsystem init)

Reconstruction of two init helpers. `0x907A` is the timer-subsystem initializer, confirming the
15-entry timer table layout: it zeroes exactly `15 * 12 = 180` bytes at `0x2000BE08` and registers
`0x901A` (the timer-fire dispatcher) as the handler.

## Behavior

- **`0x9008()`** — two-stage init wrapper: `sub_9250(); sub_8180(); return 0`.
- **`0x907A()`** — timer subsystem init:
  - `provider+72(0x2000BE08, 0, 180)` — zero the whole 15-entry timer table;
  - `gp[166] = provider+128(&timer_fire_901a)` — register the timer-fire handler (`0x901A`) and save
    the returned id byte.

## Verification

- `0x9008` — 5,000 iterations in `rv.py`; the two sub-calls are stops. Asserts the exact call order
  `[0x9250, 0x8180]` and the `0` return.
- `0x907A` — 5,000 iterations; `provider+72` and `provider+128` are stops. Asserts the fill call
  `(0x2000BE08, 0, 180)`, the register call `(&0x901A)`, and that the injected handle's low byte is
  stored at `gp[166]`.
- All 10,000 pass.

Offline static analysis only; no hardware was accessed.
