# 0x12660 — connection setup + notify

Reconstruction of the original v4.1.60 function at image offset `0x12660..0x1269E`.

## Behavior

```
[0x2000BFE0] = 1;                        // raise a busy/active flag
0x10DCC();                               // scan the connection slots
[0x2000BFC9] = 1;                        // mark this slot active  (id base 0x2000BFC8, +1)
[0x2000BFD3] = 0;                        // clear a sub-field       (id base +11)
provider+88([0x2000BFC8], 4, 32000);     // notify (id, selector 4, value 32000) (tail)
```

It sets a flag, runs the slot-scan `0x10DCC`, flips two fields of the slot block at `0x2000BFC8`, and
notifies the provider (slot +88) with the slot id, a selector of 4, and the value 32000 (0x7D00).

## Verification

- `test.py` drives the real instructions from `0x12660` in `rv.py`, with `0x10DCC` and provider `+88`
  as boundaries, over 20,000 iterations randomizing the id byte. It asserts the ordered events
  `[10dcc, p88(id, 4, 32000)]` and the three memory writes `[0x2000BFE0]=1`, `[0x2000BFC9]=1`,
  `[0x2000BFD3]=0`. All pass.

Offline static analysis only; no hardware was accessed.
