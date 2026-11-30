# 0xFD6A / 0xFDA0 / 0xFDF6 — gp[288..291] state helpers

Reconstruction of three small state helpers for the `gp[288..291]` notification state block.

## Behavior

- **`0xFD6A(a0)`** — update `gp[290]`:
  - if `a0 != 3`: `gp[290] = a0`;
  - else if `gp[290] != 0`: `gp[290] = (gp[290] == 1) ? 2 : 1` (toggle 1↔2);
  - else: `gp[290] = (([0x2000C257] & 3) == 1) ? 2 : 1` (seed from the role nibble).
- **`0xFDA0()`** — return `(uint8)gp[289]`.
- **`0xFDF6(a0)`** — `gp[288] = (a0 == 0) ? 2 : 1`; if `a0 == 0` then `gp[291] = 0`.

## Verification

- `test.py` drives the real instructions in `rv.py` (35,000 total cases), all pure functions:
  - `0xFD6A` (20,000) — random `a0`, `gp[290]`, `[0x2000C257]`; asserts the resulting `gp[290]`.
  - `0xFDA0` (5,000) — asserts the returned byte.
  - `0xFDF6` (10,000) — random `a0` / prior `gp[291]`; asserts `gp[288]` and the conditional
    `gp[291]` clear.
  - All pass.

Offline static analysis only; no hardware was accessed.
