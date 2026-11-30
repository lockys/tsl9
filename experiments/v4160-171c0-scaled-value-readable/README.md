# 0x171C0 — scaled-value helper

Reconstruction of the original v4.1.60 function at image offset `0x171C0..0x171DC`.

## Behavior

Calls a caller-supplied function (pointer in register `a5`) with `(gp[365], 1)`, then scales the
returned value:

```
r = fn(gp[365], 1);
return ((r * 10) >> 4) + 50;     /* ~ r * 10/16 + 50, 32-bit wrap on the multiply */
```

`gp[365]` holds the handler id cached by `0x173A2` / `0x172B6`; this helper turns it (via the
callee's lookup) into a scaled interval/threshold with a fixed `*10/16 + 50` affine map.

## Verification

- `test.py` drives the real instructions from `0x171C0` in `rv.py`, with the pointer in `a5` set to
  a boundary, over 20,000 iterations randomizing `gp[365]` and the callee's return `r`. It asserts the
  single forwarded call `fn(gp[365], 1)` and the return equal to `(((r*10) & 0xFFFFFFFF) >> 4) + 50`.
  All pass.

Offline static analysis only; no hardware was accessed.
