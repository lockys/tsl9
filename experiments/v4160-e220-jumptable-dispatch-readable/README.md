# 0xE220 — main dispatcher, top-level jump-table routing

Partial reconstruction of the original v4.1.60 function at image offset `0xE220` — the **top-level
jump-table routing only**. `0xE220` is the main command/notification dispatcher: it selects one of
five case handlers from a relative-offset jump table at `0x1A13C` using the index argument (`a2`), or
falls through to the default when the index exceeds 4.

The jump table was extracted from the image. Each entry is a signed 32-bit offset added to the table
base `0x1A13C`:

| index | raw word    | target  |
|-------|-------------|---------|
| 0     | 0xFFFF410A  | 0xE246  (has its own 2nd-level ~30-way sub-table) |
| 1     | 0xFFFF49FE  | 0xEB3A  |
| 2     | 0xFFFF4542  | 0xE67E  |
| 3     | 0xFFFF4810  | 0xE94C  |
| 4     | 0xFFFF4A10  | 0xEB4C  |
| >4    | —           | 0xEBAA (default) |

The five case bodies are separate, larger handlers (one with a second-level jump table) reached by
this table; they are out of scope for this routing-only reconstruction.

## Verification

- `test.py` seeds the extracted jump-table words into memory and drives the real instructions from
  `0xE220` in `rv.py`, stopping at the five case targets and the default. For every index 0..4 it
  confirms execution lands on the extracted target, and for index > 4 on the default `0xEBAA`
  (2,008 cases incl. fuzz). This both validates the jump-table extraction and reconstructs the
  dispatch routing. All pass.

Offline static analysis only; no hardware was accessed.
