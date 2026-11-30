# 0x197F0 — save → reconfigure → restore a peripheral

Reconstruction of the original v4.1.60 function at image offset `0x197F0..0x1995A` (128-byte frame).

## Behavior

A three-phase routine that reconfigures the peripheral at MMIO `0x40012400` while preserving its
register state:

1. **Snapshot** — read 16 config registers into callee-saved registers / stack temps:
   `0x40021018`, `0x40021004`, and `0x40012400 + {4,8,12,16,20,24,28,32,36,40,44,48,52,56}`.
2. **Reconfigure** — zero a 32-byte descriptor (`0x8520` memset), then run a fixed sub-call
   sequence against the `0x40012400` peripheral:
   ```
   0x19124(512, 1)
   0x1908C(0xC000)
   0x188E2(0x40012400)
   0x1892E(0x40012400, &desc)      # desc = {mode=0xE0000, flag.byte=1, rest 0}
   0x18986(0x40012400, 1)
   0x18A98(0x40012400, 1)
   0x18A6E(1)
   0x189AE(0x40012400, 16, 1, 7)
   0x18996(0x40012400, 1)
   while (0x18A8E(0x40012400, 2) == 0) ;   # poll until ready
   result = 0x18A66(0x40012400)
   0x188E2(0x40012400)
   ```
3. **Restore** — write every snapshotted value back to its original register address, then return
   `result` (the value captured from `0x18A66`).

Because the restore mirrors the snapshot exactly, the net effect on the 16 registers is identity —
they are preserved across the reconfigure.

## Verification

- `test.py` drives the real instructions from `0x197F0` in `rv.py`, with all 12 sub-calls (plus the
  `0x8520` memset, emulated to zero 32 bytes) as boundaries. Over 5,000 randomized register snapshots
  it asserts:
  - the exact ordered call list `[memset, 19124, 1908c, 188e2, 1892e, 18986, 18a98, 18a6e, 189ae,
    18996, 18a8e, 18a8e, 18a66, 188e2]` — note `0x18A8E` appears twice (returns 0 then nonzero,
    exercising the poll-until-ready loop) — and each explicitly-materialized argument;
  - the 32-byte descriptor passed to `0x1892E` equals `[0,0,0,0xE0000,0,1,0,0]`;
  - the returned value equals the `0x18A66` result.
- A dedicated final-memory check confirms all 16 snapshotted registers round-trip to their original
  values (save → restore identity). All pass.

Offline static analysis only; no hardware was accessed.
