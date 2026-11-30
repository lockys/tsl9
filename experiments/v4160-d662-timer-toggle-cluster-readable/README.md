# 0xD662 / 0xD668 / 0xD68A — gp[240..241] timer toggle cluster

Reconstruction of a `gp[240..241]` state getter, a 500-unit timer arm/disarm, and a 2-byte reset.

## Behavior

- **`0xD662()`** — return `(uint8)gp[241]`.
- **`0xD668(a0)`** — if `a0 != 0` tail `scheduler_add_9124(&cb_d50a, 0, 500, 0)`; else tail
  `timer_cancel_90b0(&cb_d50a)`.
- **`0xD68A()`** — tail `provider+72(&gp[240], 0, 2)` (zero the 2-byte block).

## Verification

- `test.py` drives the real instructions in `rv.py` (25,000 total cases):
  - `0xD662` (5,000) — asserts the returned byte.
  - `0xD668` (15,000) — `0x9124`/`0x90B0` as boundaries; asserts the arm `(0xD50A, 0, 500, 0)` for
    `a0 != 0` and the cancel of `0xD50A` otherwise.
  - `0xD68A` (5,000) — `provider+72` as a stop; asserts the tail args `(gp+240, 0, 2)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
