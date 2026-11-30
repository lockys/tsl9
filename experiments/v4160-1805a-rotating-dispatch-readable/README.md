# 0x1805A — rotating jump-table state machine

Reconstruction of the original v4.1.60 function at image offset `0x1805A..0x180EE`.

## Behavior

Each call:

1. Reads an **index** from the byte at `0x2000C926` and a **flags** byte at `0x2000C925`.
2. Dispatches through a 6-entry offset jump table at `0x1AB04` (`target = 0x1AB04 + table[idx]`) to
   one of four distinct cases (indices 4,5 alias 2,3).
3. Builds a status word by OR-ing per-case constants selected by the two low flag bits:

   | index | `flags & 1` → | `flags & 2` → |
   |-------|---------------|---------------|
   | 0 | `0x110000` | `0x440000` |
   | 1 | `0x220000` | `0x880000` |
   | 2, 4 | `0x210000` | `0x840000` |
   | 3, 5 | `0x120000` | `0x480000` |

   If `index > 5` the status word is `0` (default path).
4. Posts the status via `0x1802E(status, 200, 1)`.
5. Advances the index: `[0x2000C926] = (index + 1) % 6`.

So successive calls rotate through the six states, each emitting the flag-encoded status word for that
state. The jump-table words at `0x1AB04` are `{0xFFFFD58C, 0xFFFFD5C2, 0xFFFFD5D0, 0xFFFFD5DE,
0xFFFFD5D0, 0xFFFFD5DE}`, resolving to case entries `0x18090 / 0x180C6 / 0x180D4 / 0x180E2` (×2).

## Verification

- `test.py` drives the real instructions from `0x1805A` in `rv.py`, with the jump-table words
  preloaded into memory and `0x1802E` as a boundary, over 20,000 iterations randomizing the index
  (weighted to hit `0..6`) and the flags byte. It asserts the `0x1802E(status, 200, 1)` call with the
  per-case flag-encoded `status`, and that `[0x2000C926]` becomes `(index + 1) % 6`. All pass.

Offline static analysis only; no hardware was accessed.
