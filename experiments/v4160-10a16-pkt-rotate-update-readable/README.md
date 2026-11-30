# 0x10A16 — rotating packet updater (3-way table)

Reconstruction of the original v4.1.60 function at image offset `0x10A16..0x10AC4`. Part of the same
per-type packet-update family as `0x108D8` / `0x10944` / `0x109C4`.

## Behavior

```
r = 0x1083C(&0x105EC, pkt);
if (r == 0 || [0x2000BFB8] == 0) return;
idx = (pkt[4] + 1) % 15;  pkt[5] = 48;  pkt[4] = idx;          // rotate the sub-index (mod 15)
if      ([0x2000BFC4] != 0)  { pkt[3] = T1[idx]; pkt[6..7] = 0x2E2B; pkt[8..10] = 0; }
else if (le16(pkt+6) == 0)   { pkt[3] = T2[idx]; }
else                         { pkt[3] = T3[idx]; pkt[6..7] = 0x595D; pkt[8..10] = 0; }
0x12A08(pkt);                                                   // send (tail)
```

It advances a rotating sub-index `pkt[4]` (mod 15), fixes `pkt[5] = 48`, and selects the type byte
`pkt[3]` from one of three firmware byte tables depending on a second flag `[0x2000BFC4]` and the
current `pkt[6..7]` field; two of the three branches also stamp a fixed `pkt[6..7]` constant and clear
`pkt[8..10]`. Tables `T1=0x1A518`, `T2=0x1A528`, `T3=0x1A538`; predicate `0x105EC`.

## Verification

- `test.py` drives the real instructions from `0x10A16` in `rv.py`, with `0x1083C` and `0x12A08` as
  boundaries and the three 16-byte tables preloaded with controlled values, over 20,000 iterations
  randomizing `pkt[4]`/`pkt[6]`/`pkt[7]`, the enable flag, the second flag, the `0x1083C` return, and
  the tables. It asserts the gate, the rotated `pkt[4]` / `pkt[5]=48`, the correct table-selected
  `pkt[3]` for each of the three branches, the fixed `pkt[6..7]` constants and cleared `pkt[8..10]` in
  the T1/T3 branches, and the `0x12A08(pkt)` send. All pass.

Offline static analysis only; no hardware was accessed.
