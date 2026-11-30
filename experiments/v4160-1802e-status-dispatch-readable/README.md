# 0x1802E — status dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x1802E..0x18058`. This is the
common sink that the status wrappers (`0x180F0`, `0x18110`, `0x181D0`, `0x1805A`, …) tail-forward into.

## Behavior

Given `(status, code, overwrite)` (regs `a0`, `a1`, `a2`):

```
[0x2000C928].byte = code          # record the latest code
[0x2000C927].byte = 0             # clear a pending-flag byte
if (overwrite == 0)
    status |= [0x2000C92C]        # merge with the existing status bits
[0x2000C92C].word = status        # publish the status bitfield
0x17F80()                         # tail-call (notify)
```

So with `overwrite == 0` the caller **accumulates** status bits into `0x2000C92C`; with a non-zero
third argument it **replaces** them. The global addresses are PC-relative
(`auipc a5,0x1FFF5` → base `= pc + 0x1FFF5000`).

## Verification

- `test.py` drives the real instructions from `0x1802E` in `rv.py`, with `0x17F80` as a boundary,
  over 20,000 iterations randomizing `status`, `code`, `overwrite` (weighted to hit `0`), and the
  pre-existing status word. It asserts the `code` byte store at `0x2000C928`, the zero store at
  `0x2000C927`, the status word at `0x2000C92C` equal to `status | old` (merge) or `status`
  (overwrite), and the single `0x17F80` tail call. All pass.

Offline static analysis only; no hardware was accessed.
