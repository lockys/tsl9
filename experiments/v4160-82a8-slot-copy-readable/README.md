# 0x82A8 — slot-table read/write

Reconstruction of the original v4.1.60 function at image offset `0x082A8..0x082D0`. This is the 12-byte
slot accessor that many command dispatchers use (e.g. `0x82A8(1, cmd, &buf)` reads the slot for `cmd`;
it was a boundary in `0x17CF4`, `0x1824C`, `0x12C32`, …).

## Behavior

```
slot = &table[idx];                     // table[] : 12-byte entries at RAM 0x2000C1B8
if (dir != 0) provider+76(buf, slot, 12);   // read:  copy slot -> buf
else          provider+76(slot, buf, 12);   // write: copy buf  -> slot
```

It computes the slot address `0x2000C1B8 + idx * 12` and copies 12 bytes in the direction selected by
`dir`: non-zero reads the slot into the caller's buffer, zero writes the buffer into the slot. The copy
is a tail call through the memcpy-style provider slot +76.

## Verification

- `test.py` drives the real instructions from `0x082A8` in `rv.py`, with provider `+76` as a boundary,
  over 20,000 iterations randomizing `dir` and `idx`. It asserts the computed slot address
  `0x2000C1B8 + idx*12`, and the `provider+76` source/destination order for both directions
  (read vs write). All pass.

Offline static analysis only; no hardware was accessed.
