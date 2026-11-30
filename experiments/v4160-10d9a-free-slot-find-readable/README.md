# 0x10D9A — free-slot finder

Reconstruction of the original v4.1.60 function at image offset `0x10D9A..0x10DCA`.

## Behavior

Scans a 3-entry slot table and returns the index of the first empty slot. Each slot carries a 16-bit
id field where `0xFFFE` marks "empty"; the ids live at `0x2000BFEE`, `0x2000BFFA`, `0x2000C006`
(12-byte stride). Returns `0`/`1`/`2` for the first empty slot, or `3` if all three are occupied.

This is the same `0xFFFE`-empty slot-table convention seen in the firmware's connection/characteristic
tables; the caller uses the returned index to claim a slot.

## Verification

- `test.py` drives the real instructions from `0x10D9A` in `rv.py` (pure, no boundaries), over 20,000
  iterations randomizing each of the three slot ids (weighted to hit the `0xFFFE` marker). It asserts
  the returned index against the first-empty-or-3 model. All pass.

Offline static analysis only; no hardware was accessed.
