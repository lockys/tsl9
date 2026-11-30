# 0xA38E — retry/accept boolean decision helper

Reconstruction of the original v4.1.60 function at image offset `0xA38E..0xA3CA`. It combines a
small counter (`gp[357]`) with the results of two status queries (sub-calls `0x8202` and `0xABF2`)
and returns a 1-bit verdict. It sits on the connection retry / accept path (e.g. called from
`0xA3FA`).

## Behavior

`0xA38E()`:

- `n = (uint8)gp[357] - 1` (kept as a byte);
- `sA = status_8202()`;
- if `(uint8)n > 1` → return `(sA != 0) ? 0 : 1` (busy unless the first status is clear);
- else `sB = status_abf2()`;
  - if `sB != 0` → return `(sA != 0) ? (sA & 1) : 1`;
  - else → return `sA & 1`.

The result is always masked to one bit.

## Verification

- `test.py` drives the real instructions from `0xA38E` in `rv.py` with **boundary injection**: the
  two sub-calls `0x8202` and `0xABF2` are set as stops, and on each hit a controlled return value is
  injected before continuing at the captured `ra`. It verifies **all 3,840 combinations** of
  `gp[357]` (0..255) × `sA` ∈ {0,1,2,0x100,0xFFFFFFFF} × `sB` ∈ {0,1,2} against an independent model.
  All pass.

Offline static analysis only; no hardware was accessed.
