# 0x175E8 — connection-subsystem init

Reconstruction of the original v4.1.60 function at image offset `0x175E8..0x17664`.

## Behavior

1. `prov72(&0x2000C7A0, 0, 268)` — zero the 268-byte connection state block at RAM `0x2000C7A0`
   (the block that `0x17574` writes and `0x173EE` tears down).
2. `[0x2000C7A0] = (byte) prov128(&0x17476)` — register the flag dispatcher `0x17476`
   (`v4160-17476-*`) and cache the returned handler id at the state-block base.
3. `prov72(&desc, 0, 32)` — zero a 32-byte local descriptor, fill it, and register it via
   `prov452(&desc)`:

   | field | offset | value |
   |-------|--------|-------|
   | `kind` (half) | +0 | `0x2501` |
   | `uuid_lo` (word) | +8 | `0x8E89BED6` |
   | `uuid_hi` (word) | +12 | `0x555555` |
   | `parse_fn` (word) | +16 | `&0x174EE` |
   | `flags` (byte) | +25 | `4` |

   All other bytes stay `0`.

Both embedded code addresses are PC-relative: `0x1760C − 406 = 0x17476` (dispatcher) and
`0x17644 − 342 = 0x174EE` (parse handler). The `0x8E89BED6`/`0x555555`/`0x2501` constants look like a
128-bit UUID / handle the descriptor advertises.

## Verification

- `test.py` drives the real instructions from `0x175E8` in `rv.py`, with providers `+72`/`+128`/`+452`
  as boundaries (`+72` emulated as a fill so the descriptor is deterministic), over 20,000 iterations
  randomizing the registration-id return. It asserts the ordered call list, the `prov72` arguments
  (`0x2000C7A0,0,268` and `buf,0,32`), the `prov128(0x17476)` registration, the cached id byte at
  `0x2000C7A0`, and the exact 32-byte descriptor passed to `prov452` (including `parse_fn == 0x174EE`
  and the zeroed padding). All pass.

Offline static analysis only; no hardware was accessed.
