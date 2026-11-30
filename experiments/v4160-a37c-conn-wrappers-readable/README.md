# 0xA37C / 0xA2EA — connection state-machine wrappers

Reconstruction of two thin wrappers around the connection state machine (`0xA204`).

## Behavior

- **`0xA37C()`** — tail-call `provider+72(&gp[172], 0, 5)`: zero the 5-byte conn-mode state region at
  `gp[172]`.
- **`0xA2EA()`** — tail-call `0xA204(1)` (the connection-command dispatcher with argument 1).

## Verification

- `test.py` drives the real instructions in `rv.py` over 10,000 iterations:
  - `0xA37C` (5,000) — `provider+72` as a stop; asserts the tail args `(gp+172, 0, 5)`.
  - `0xA2EA` (5,000) — `0xA204` as a stop; asserts it is tail-reached with `a0 == 1`.
  - All pass.

Offline static analysis only; no hardware was accessed.
