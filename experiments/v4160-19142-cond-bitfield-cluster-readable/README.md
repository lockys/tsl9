# 0x19142 / 0x19160 / 0x1917E — conditional bit-field set/clear cluster

Reconstruction of three identical helpers (image offsets `0x19142`, `0x19160`, `0x1917E`) in the
`0x40021000` config block. Each takes `(mask, flag)`:

- `flag != 0` → `reg |= mask` (set the masked bits)
- `flag == 0` → `reg &= ~mask` (clear the masked bits)

They differ only in the target word:

| Fn | Register |
|----|----------|
| `0x19142` | `0x4002101C` |
| `0x19160` | `0x4002100C` |
| `0x1917E` | `0x40021010` |

`0x19142` is the first sub-call of the subsystem init `0x19B56` (called as
`0x19142(0x18000000, 1)` → set bit 27 of `0x4002101C`).

## Verification

- `test.py` drives the real instructions for all three in `rv.py` (pure MMIO), over 20,000
  iterations × 3 registers. Each iteration preloads the target with a random word and runs the
  routine with a random `(mask, flag)`, asserting the register equals `flag ? (v|mask) : (v & ~mask)`.
  All pass.

Offline static analysis only; no hardware was accessed.
