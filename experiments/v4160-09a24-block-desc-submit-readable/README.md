# 0x09A24 — block-transfer descriptor submit

Reconstruction of the original v4.1.60 function at image offset `0x09A24..0x09A40`. This is the
`0x9A24(dst, val, len)` fill/transfer helper used throughout the init code (e.g.
`0x9A24(0x40010C00, 256, 24)` in `0x17040`).

## Behavior

```
desc = { .half[0] = (uint16)val, .half[1] = 0, .word[1] = 3, .word[2] = len };  // 12-byte descriptor
0x18F88(dst, &desc, len);                                                       // submit to the block engine
```

It builds a 12-byte descriptor on the stack — a 16-bit parameter (`val`), a fixed operation code `3`,
and a byte count (`len`) — and hands it to the block engine `0x18F88` together with the destination and
length. It is not a plain `memset`: it submits a hardware block fill/transfer request.

## Verification

- `test.py` drives the real instructions from `0x09A24` in `rv.py`, with `0x18F88` as a boundary, over
  20,000 iterations randomizing `dst`, `val`, `len`. It asserts the `0x18F88(dst, &desc, len)` call and
  the four descriptor fields (`half[0]=val`, `half[1]=0`, `word[1]=3`, `word[2]=len`). All pass.

Offline static analysis only; no hardware was accessed.
