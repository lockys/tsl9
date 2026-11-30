# 0xF82C / 0xF838 / 0xF84A — 0x2000BF90 field-block helpers

Reconstruction of three helpers for the `0x2000BF90..` field-state block (24 bytes, polled by the
periodic task `0xE0BA`).

## Behavior

- **`0xF82C()`** — `[0x2000BF9A] = 1`.
- **`0xF838()`** — `[0x2000BF94] = [0x2000BF93]` (snapshot current → previous).
- **`0xF84A()`** — tail `provider+72(0x2000BF90, 0, 24)` (zero the 24-byte block).

## Verification

- `test.py` drives the real instructions in `rv.py` (15,000 total cases):
  - `0xF82C` (5,000) — asserts `[0x2000BF9A]` becomes 1;
  - `0xF838` (5,000) — asserts `[0x2000BF94]` takes `[0x2000BF93]`;
  - `0xF84A` (5,000) — `provider+72` as a stop; asserts the tail args `(0x2000BF90, 0, 24)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
