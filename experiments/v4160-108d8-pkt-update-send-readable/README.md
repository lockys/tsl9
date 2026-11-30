# 0x108D8 / 0x10936 — packet-header update + send

Reconstruction of the original v4.1.60 functions at image offsets `0x108D8..0x10934` and
`0x10936..0x10942`.

## Behavior

- **`0x108D8(pkt)`**:
  ```
  r = 0x1083C(&0x1056E, pkt);         // run the 0x1056E descriptor predicate (via the busy-reschedule wrapper)
  if (r == 0) return;
  if ([0x2000BFB8] == 0) return;      // subsystem disabled
  pkt[3]  = 10;                       // frame type
  pkt[9]  = (pkt[9] + 16) & 0xFF;     // advance the sequence field in steps of 16
  pkt[10] = T2[pkt[9] >> 4];          // table (0x1A4E4) lookup keyed by the new high nibble
  0x12A08(pkt);                       // send (tail)
  ```
- **`0x10936(pkt)`** — tail-calls `0x1083C(&0x1059C, pkt)`: the same wrapper with the other
  empty-descriptor predicate (`v4160-10556-*` / `v4160-105d0-*`).

The two predicate pointers and the table base are PC-relative (`auipc 0x108E0 − 882 = 0x1056E`,
`auipc 0x10938 − 924 = 0x1059C`, `auipc 0x10904 − 1056 = 0x1A4E4`).

## Verification

- `test.py` drives the real instructions in `rv.py`, with `0x1083C` and `0x12A08` as boundaries and
  the 16-byte table `T2` preloaded with controlled values, over 20,000 iterations randomizing the
  packet `pkt[9]`, the enable flag, the `0x1083C` return, and the table. It asserts: the
  `0x1083C(0x1056E, pkt)` call; the early return when the predicate returns 0 or the flag is clear;
  and — on the active path — the written `pkt[3]=10`, advanced `pkt[9]`, `pkt[10]=T2[pkt[9]>>4]`, and
  the `0x12A08(pkt)` send. `0x10936` is checked to tail-call `0x1083C(0x1059C, pkt)`. All pass.

Offline static analysis only; no hardware was accessed.
