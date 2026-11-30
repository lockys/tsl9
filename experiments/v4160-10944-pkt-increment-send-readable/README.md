# 0x10944 — packet field increment + send

Reconstruction of the original v4.1.60 function at image offset `0x10944..0x109C2`.

## Behavior

Gated like `0x108D8`, it bumps two big-endian 16-bit fields and a byte of a packet, then sends it:

```
r = 0x1083C(&0x105C4, pkt);         // run the 0x105C4 (type==4) predicate via the busy-reschedule wrapper
if (r == 0) return;
if ([0x2000BFB8] == 0) return;      // subsystem disabled
be16(pkt+4) += 200;                 // big-endian 16-bit field pkt[4..5]
be16(pkt+6) += 200;                 // big-endian 16-bit field pkt[6..7]
pkt[8] += 25;
0x12A08(pkt);                       // send (tail)
```

The fields are stored big-endian: the firmware reads `(hi<<8)|lo`, adds 200, and byte-swaps the value
back before the little-endian `sh` store. This looks like a periodic position/coordinate increment
inside a report packet (two 16-bit axes stepped by 200, a counter stepped by 25). The predicate pointer
is PC-relative (`auipc 0x1094C − 904 = 0x105C4`).

## Verification

- `test.py` drives the real instructions from `0x10944` in `rv.py`, with `0x1083C` and `0x12A08` as
  boundaries, over 20,000 iterations randomizing packet bytes `pkt[4..8]`, the enable flag, and the
  `0x1083C` return. It asserts the `0x1083C(0x105C4, pkt)` call, the early return when the predicate
  returns 0 or the flag is clear, and — on the active path — both big-endian `+200` field updates, the
  `pkt[8] += 25`, and the `0x12A08(pkt)` send. All pass.

Offline static analysis only; no hardware was accessed.
