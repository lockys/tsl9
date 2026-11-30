# 0x181D0 — code→value map + timer arm

Reconstruction of the original v4.1.60 function at image offset `0x181D0..0x18212`.

## Behavior

Classifies a signed `code` into a small value, arms a timer, and tail-forwards:

| `code` (signed) | value |
|-----------------|-------|
| `1`  | 1 |
| `-1` | 2 |
| `> 1` | 32 |
| otherwise (`0` or `<= -2`) | 16 |

Then:

```
0x9124(0x181A0, 1, 50, 0)     # schedule callback 0x181A0 after 50 ticks
return 0x1802E(value, 200, 1) # tail call
```

The scheduled callback `0x181A0` is a PC-relative pointer (`auipc a0,0; addi a0,a0,-88` →
`0x181F8 − 88 = 0x181A0`), the neighbouring function.

## Verification

- `test.py` drives the real instructions from `0x181D0` in `rv.py`, with `0x9124` and `0x1802E` as
  boundaries, over 20,000 iterations (weighted to hit the boundary codes `0, 1, -1, 2, >1, <=-2`). It
  asserts the ordered events `[9124(0x181A0,1,50,0), 1802E(value,200,1)]` with `value` from the
  signed-code map, and that the return equals the `0x1802E` result. The `0x9124` first argument
  equalling `0x181A0` validates the auipc/addi pointer. All pass.

Offline static analysis only; no hardware was accessed.
