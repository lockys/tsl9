# 0xF0B0 / 0xF0C6 — notification-pump reset helpers

Reconstruction of two reset helpers for the notification-pump state region.

## Behavior

- **`0xF0B0()`** — tail `provider+72(0x2000BF84, 0, 12)`: zero the 12-byte pump counter block
  (`0x2000BF84..0x2000BF8F`, covering the pulse index/count/table-pointer/sequence globals).
- **`0xF0C6()`** — `[0x2000BF96] = 0`.

## Verification

- `test.py` drives the real instructions in `rv.py` (10,000 total cases):
  - `0xF0B0` (5,000) — `provider+72` as a stop; asserts the tail args `(0x2000BF84, 0, 12)`.
  - `0xF0C6` (5,000) — asserts `[0x2000BF96]` is cleared.
  - All pass.

Offline static analysis only; no hardware was accessed.
