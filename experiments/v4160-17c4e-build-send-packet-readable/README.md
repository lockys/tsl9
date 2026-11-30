# 0x17C4E — build & send packet

Reconstruction of the original v4.1.60 function at image offset `0x17C4E..0x17CB0`. This is the
routine the state machines poke (`0x18440`, `0x17F80` call `0x17C4E()`).

## Behavior

Assembles a small packet on the stack from a global identifier and passes its address to `0x12A08`:

```
buf.half[0] = 1267 (0x04F3);        # fixed type/length word
buf.byte[2] = [0x2000C924];         # G[4] (5th id byte)
buf.byte[3..6] = [0x2000C920].word; # G[0..3] (little-endian)
buf.byte[11] = 0;
0x12A08(&buf);
```

The global `G` is a 5-byte identifier at RAM `0x2000C920` (PC-relative: `auipc 0x17C5A − 826`). The
packet places `G[4]` first, then the `G[0..3]` word — a fixed reordering — behind the constant
`0x04F3` header, then hands the buffer to the sender `0x12A08`.

## Verification

- `test.py` drives the real instructions from `0x17C4E` in `rv.py`, with `0x12A08` as a boundary, over
  20,000 iterations randomizing the `G` word and `G[4]` byte. It asserts the assembled packet bytes
  (`[F3, 04, G[4], G0, G1, G2, G3]` and `buf[11] == 0`) and the `0x12A08(&buf)` call with the correct
  buffer address. All pass.

Offline static analysis only; no hardware was accessed.
