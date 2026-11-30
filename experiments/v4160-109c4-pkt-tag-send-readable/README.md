# 0x109C4 / 0x10A00 — minimal packet taggers

Reconstruction of two small packet taggers (image offsets `0x109C4..0x109FE`, `0x10A00..0x10A14`).
Both are part of the same per-type packet-update family as `0x108D8` / `0x10944`.

## Behavior

- **`0x109C4(pkt)`** — `r = 0x1083C(&0x105D0, pkt); if (r && [0x2000BFB8]) { pkt[3] = 2; 0x12A08(pkt); }`
  (run the `0x105D0` descriptor predicate via the busy-reschedule wrapper, and if it and the enable
  flag pass, set the type byte to 2 and send).
- **`0x10A00(pkt)`** — `if ([0x2000BFB8]) { pkt[6] = 8; 0x12A08(pkt); } else return;` (flag-gated:
  set `pkt[6] = 8` and send).

The predicate pointer is PC-relative (`auipc 0x109CC − 1020 = 0x105D0`); the enable flag is the shared
`[0x2000BFB8]`.

## Verification

- `test.py` drives the real instructions in `rv.py`, with `0x1083C` and `0x12A08` as boundaries, over
  20,000 iterations randomizing the enable flag, the `0x1083C` return, and the relevant packet bytes.
  For `0x109C4` it asserts the `0x1083C(0x105D0, pkt)` call and that `pkt[3]=2` + send happen exactly
  when both the predicate and flag pass (and `pkt[3]` is untouched otherwise). For `0x10A00` it asserts
  `pkt[6]=8` + send exactly when the flag is set, else a plain return. All pass.

Offline static analysis only; no hardware was accessed.
