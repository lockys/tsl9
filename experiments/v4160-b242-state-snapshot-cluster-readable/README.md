# 0xB242 / 0xB5C6 / 0xB5E0 — state-snapshot / reset helpers

Reconstruction of three helpers for the connection change-detection state block at `0x2000BEEC`.

## Behavior

- **`0xB242()`** — tail `provider+72(&gp[196], 0, 3)`: zero the 3-byte `gp[196]` block.
- **`0xB5C6()`** — shift current → previous: `[0x2000BEEF] = [0x2000BEEE]`;
  `[0x2000BEED] = [0x2000BEEC]`.
- **`0xB5E0()`** — tail `provider+72(0x2000BEEC, 0, 16)`: zero the 16-byte change-detection block.

## Verification

- `test.py` drives the real instructions in `rv.py` (15,000 total cases):
  - `0xB242` (5,000) — `provider+72` as a stop; asserts the tail args `(gp+196, 0, 3)`.
  - `0xB5C6` (5,000) — random four-byte block; asserts the two "previous" bytes get the current
    values and the source bytes are unchanged.
  - `0xB5E0` (5,000) — asserts the tail args `(0x2000BEEC, 0, 16)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
