# 0x1811A / 0x18128 — status-notify / arm entry

Reconstruction of the original v4.1.60 function at image offset `0x1811A..0x1819E`, which feeds the
rotating dispatcher `0x1805A` (`v4160-1805a-*`). It has two entry points.

## Behavior

- **`0x1811A(set, clear, chain)`** computes `mask = (~clear & [0x2000C925]) | set`.
- **`0x18128(set, clear, chain, mask)`** takes `mask` directly in register `a5`.

Both then OR `set` into the mask and run the common body:

```
[0x2000C925].byte = mask            # publish the flags byte that 0x1805A reads
[0x2000C926].byte = 0               # reset the rotating-dispatch index
if (clear != 0)      0x9454(2)
else if (set != 0)   0x9454(300)
if ((mask & 0xFF) == 0) {           # idle
    0x90B0(&0x1805A); 0x18110();
} else {                            # active
    0x1805A(0); 0x9124(&0x1805A, 1, 8000, 0);
}
if (chain != 0) 0x13D48()           # optional tail chain
```

So it updates the flags/index state that the rotating state machine consumes, then either arms the
dispatcher for later (idle) or runs it immediately and reschedules it (active). The two `0x1805A`
pointers are PC-relative (`0x18164 − 266` and `0x18186 − 300`, both `0x1805A`); the clear of
`0x2000C926` resets the mod-6 index.

## Verification

- `test.py` drives the real instructions from both entries in `rv.py`, with `0x9454`/`0x1805A`/
  `0x9124`/`0x90B0`/`0x18110`/`0x13D48` as boundaries, over 20,000 iterations randomizing `set`,
  `clear`, `chain`, the pre-existing `0x2000C925` byte, and (for `0x18128`) the `a5` mask. It compares
  the ordered event list, the exit (return vs tail-`0x13D48`), the published flags byte at
  `0x2000C925`, and the cleared index at `0x2000C926` against an independent model. The scheduler and
  arm targets equalling `0x1805A` validate the auipc computations. All pass.

Offline static analysis only; no hardware was accessed.
