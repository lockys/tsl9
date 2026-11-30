# 0x196C4 — descriptor-field combiner

Reconstruction of the original v4.1.60 function at image offset `0x196C4..0x1971C`. It folds eight
source halfwords into the destination's control halfword, clears one status bit, and copies one
further halfword. All accesses are 16-bit register-style loads/stores; there are no sub-calls.

## Behavior

`0x196C4(dst, src)` (both pointers to halfword-addressed register blocks):

- `dst[0] = (dst[0] & 0x3040) | (src@0 | src@2 | src@4 | src@6 | src@8 | src@10 | src@12 | src@14)`
  — OR together the eight source halfwords at byte offsets 0..14, preserving bits 6/12/13 of the old
  destination control word.
- `dst@28 &= ~0x800` — clear bit 11 of the halfword at byte offset 28.
- `dst@16 = src@16` — copy the halfword at byte offset 16 across.

## Verification

- `test.py` drives the real instructions from `0x196C4` in `rv.py` over 20,000 iterations,
  randomizing the destination halfwords at offsets 0/16/28 and the nine source halfwords. It asserts
  all three destination results (folded control word, cleared-bit field, copied halfword) match the
  independent model exactly. All pass.

Offline static analysis only; no hardware was accessed.
