# 0xA9DE / 0xA9E8 — state getter + status classifier

Reconstruction of a state-byte getter and a 2×2-bit status-word classifier.

## Behavior

- **`0xA9DE()`** — return `(uint8)[0x2000BEDC]` (a state byte used by the `0xFB1E`/`0xFB5E`/`0xFE08`
  polls).
- **`0xA9E8()`** — classify the status word at `0x2000C272`: `lo = (hw >> 4) & 3`,
  `hi = (hw >> 12) & 3`; return 1 if either field is 1 (state 1 takes priority), 2 if either field is
  2, else 0.

## Verification

- `test.py` drives the real instructions in `rv.py`:
  - `0xA9DE` (5,000) — asserts the returned byte.
  - `0xA9E8` (30,000) — random 16-bit status word; asserts the classified 0/1/2 result.
  - All 35,000 pass.

Offline static analysis only; no hardware was accessed.
