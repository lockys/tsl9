# 0x10AC6 / 0x10B0A — frame-type → action-code decoders

Reconstruction of two frame-type decoders (image offsets `0x10AC6..0x10B08`, `0x10B0A..0x10B5E`),
companions to `0x10870`. Each tests packet bytes by bit priority and tail-calls `0x106C0` with the
resulting action code.

## Behavior

- **`0x10AC6(ptr)`** — on `ptr[3]` (type) and `ptr[4]`:

  | condition (first match) | code |
  |---|---|
  | `type & 64` | 83 |
  | `ptr[4] & 32` | 84 |
  | `type & 0x80` | 85 |
  | `ptr[4] & 16` | 86 |
  | `(type & 16) == 0` | 82 |
  | else | 87 |

- **`0x10B0A(ptr)`** — first sets `[0x2000BFC4] = 1` (the second subsystem flag), then on `ptr[4]` /
  `ptr[5]`:

  | condition (first match) | code |
  |---|---|
  | `ptr[4] & 64` | 87 |
  | `ptr[5] & 1` | 86 |
  | `ptr[5] & 2` | 84 |
  | `(ptr[5] & 4) == 0` | 82 |
  | `ptr[4] & 16` | 83 |
  | `(ptr[4] & 32) == 0` | 82 |
  | else | 85 |

Both forward the code through `0x106C0` (→ `0xEBAC`).

## Verification

- `test.py` drives the real instructions for both in `rv.py`, with `0x106C0` as the boundary, over
  20,000 iterations randomizing `ptr[3]`/`ptr[4]`/`ptr[5]`. It asserts the priority-decoded code for
  each against an independent model, and that `0x10B0A` sets `[0x2000BFC4] = 1`. All pass.

Offline static analysis only; no hardware was accessed.
