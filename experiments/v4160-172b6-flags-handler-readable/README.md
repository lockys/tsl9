# 0x172B6 — flags event handler

Reconstruction of the original v4.1.60 function at image offset `0x172B6..0x1731E`. This is the
handler registered by `0x173A2` (`prov128(&0x172B6)`).

## Behavior

Dispatches on the low bits of `flags` and returns `flags` with the handled bit toggled off:

- **`flags & 1`** — call `0x171DE()`; read `struct = *(gp+84)`; `hi = struct[8] & 15`. If
  `(struct[3] & 15) == 15` **and** `0x829E() == 1`, clamp `hi` to `<= 3`. Call `0xA2EE(hi)`.
  Return `flags ^ 1`.
- **else `flags & 2`** — call `0x13D48()`; return `flags ^ 2`.
- **else** — return `0`.

The `struct[3] & 15 == 15` test keys on a frame/type nibble; the `0x829E()` gate then selects whether
the `hi` field (`struct[8] & 15`) is clamped before being passed to `0xA2EE`.

## Verification

- `test.py` drives the real instructions from `0x172B6` in `rv.py`, with `0x171DE`/`0x829E`/`0xA2EE`/
  `0x13D48` as boundaries, over 20,000 iterations. Each randomizes `flags`, the `struct[3]`/`struct[8]`
  bytes at `*(gp+84)`, and the `0x829E` return (weighted to hit `1`). It compares both the ordered
  side-effect event list (including the conditional `0x829E` call and the `0xA2EE` argument) and the
  return value against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
