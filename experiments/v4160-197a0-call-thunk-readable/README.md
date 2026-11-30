# 0x197A0 — argument-reordering call thunk

Reconstruction of the original v4.1.60 function at image offset `0x197A0..0x197B6`.

## Behavior

A tiny forwarding thunk. It receives three values in `a0`, `a1`, `a2` and a function
pointer in `a5` (incoming `a3`/`a4` are ignored), then calls:

```
fn(a2, a0, a1 << 2)
```

and always returns `0`. The `ra` is saved/restored around the call (so the callee returns here),
and `a1` is scaled by 4 (`slli a2, a1, 0x2`) — consistent with turning an element index into a
byte offset before the forwarded call.

## Verification

- `test.py` drives the real instructions from `0x197A0` in `rv.py`, with the pointer in `a5`
  set to a boundary address, over 20,000 fully-randomized `(a0,a1,a2,a3,a4)` tuples. It asserts
  the three outgoing argument registers equal `(a2, a0, (a1<<2)&0xFFFFFFFF)`. All pass.
- `returns 0` and the `ra` save/restore are structural (`li a0,0; ret` after the call).

Offline static analysis only; no hardware was accessed.
