# 0xD69C / 0xD754 / 0xD75A — connection-parameter unpacker

Reconstruction of the connection-parameter unpacker and its accessors. `0xD69C` unpacks four 10-bit
fields from `conn[4..9]`, detects changes against the stored copies (`gp[244/246/248/250]`), and on
change repacks them into `gp[252]` (plus the spill byte of `gp[256]`) before tail-calling the apply
routine `0x13C4E`.

## Field layout (10-bit each)

- `f0 = (conn[4] >> 4) | ((conn[5] & 63) << 4)`
- `f1 = (conn[6] << 2) | (conn[5] >> 6)`
- `f2 = ((conn[8] & 3) << 8) | conn[7]`
- `f3 = ((conn[9] & 15) << 6) | (conn[8] >> 2)`

## Behavior

`0xD69C(conn)`:

- extract `f0..f3`;
- if `gp[244..250]` already equal `f0..f3`: return (unchanged);
- else store them; `gp[252] = f0 | (f1<<10) | (f2<<20) | ((f3&3)<<30)`;
  `gp[256] = (gp[256] & ~0xFF) | ((f3 >> 2) & 0xFF)`; tail `apply_13c4e()`.

`0xD754()` — return `&gp[252]`.  `0xD75A()` — tail `provider+72(&gp[252], 0, 5)`.

## Verification

- `test.py` drives the real instructions in `rv.py` over 30,000 iterations for `0xD69C` (30% with
  stored copies pre-matching the extracted fields, to exercise the no-change path) plus 3,000 ×2 for
  the accessors. For changed cases it asserts the four stored halfwords, the packed `gp[252]`, the
  `gp[256]` spill byte, and the tail to `0x13C4E`; for unchanged it asserts the plain return. All
  36,000 pass.

Offline static analysis only; no hardware was accessed.
