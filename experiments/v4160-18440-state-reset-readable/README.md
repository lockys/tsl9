# 0x18440 — state-reset around 0x17C4E

Reconstruction of the original v4.1.60 function at image offset `0x18440..0x18486`.

## Behavior

Clears globals in the `0x2000C9xx` slot/state region and runs `0x17C4E`, with an extra pass gated
on a flag. The global addresses are PC-relative (`auipc a5,0x1FFF4` → base `= pc + 0x1FFF4000`):

```
[0x2000C932].byte = 0          # unconditional
[0x2000C920].word = 0          # unconditional
0x17C4E()
if ([0x2000C944].byte != 0) && (flags & 2):
    [0x2000C944].byte = 0      # clear the gate it just tested
    [0x2000C920].word = 0
    0x17C4E()                  # tail call
```

So it always resets a (byte, word) pair and pokes `0x17C4E`; when a pending gate byte is set and the
caller requests mode 2, it also consumes that gate and resets again.

## Verification

- `test.py` drives the real instructions from `0x18440` in `rv.py`, with `0x17C4E` as a boundary,
  over 20,000 iterations randomizing `flags`, the gate byte, and the pre-existing global values. It
  asserts the unconditional clears of `0x2000C932`/`0x2000C920`, the `0x17C4E` call count (1 normally,
  2 when the branch is taken), and that the gate `0x2000C944` is cleared iff the branch runs (and left
  untouched otherwise). The landing addresses confirm the auipc/`+0x1FFF4000` global computations.
  All pass.

Offline static analysis only; no hardware was accessed.
