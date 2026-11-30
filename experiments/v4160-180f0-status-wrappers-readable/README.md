# 0x180F0 / 0x18110 — status-dispatcher wrappers

Reconstruction of two thin wrappers (image offsets `0x180F0..0x1810C` and `0x18110..0x18118`) that
forward into the `0x1802E` status dispatcher with fixed trailing arguments.

## Behavior

- **`0x180F0(arg)`** — call `0x1552A(0)`, then tail-call `0x1802E(arg, 200, 1)` and return its result.
- **`0x18110()`** — tail-call `0x1802E(0, 3, 1)` and return its result. (This is the one the retry
  callback `0x181A0` tail-calls.)

The `(200, 1)` / `(3, 1)` trailers are the same `(a1, a2)` shape seen at other `0x1802E` call sites
(e.g. `0x181D0` uses `0x1802E(value, 200, 1)`).

## Verification

- `test.py` drives the real instructions for both entries in `rv.py`, with `0x1552A` and `0x1802E`
  as boundaries, over 20,000 iterations with randomized argument and `0x1802E` return. It asserts the
  ordered events (`[1552a(0), 1802e(arg,200,1)]` for `0x180F0`; `[1802e(0,3,1)]` for `0x18110`) and
  that each returns the `0x1802E` result. All pass.

Offline static analysis only; no hardware was accessed.
