# 0x090B0 — timer/callback cancel

Reconstruction of the original v4.1.60 function at image offset `0x090B0..0x09122`. This is one of the
core scheduler primitives, heavily referenced across the firmware (and used as a boundary in many
earlier reconstructions).

## Behavior

Searches a 15-entry timer table at RAM `0x2000BE08` (12-byte stride; each entry has a callback at `+4`
and a context at `+8`) for the first entry whose callback equals `cb`:

```
for (i = 0; i < 15; i++)
    if (table[i].cb == cb) {
        if (table[i].ctx != 0) provider+104(table[i].ctx);   // free the context
        table[i].cb = 0; table[i].ctx = 0;                    // clear the slot
        provider+92(gp[166], 1 << i);                         // notify the scheduler (slot bitmask) (tail)
        return;
    }
return 1;                                                     // not found
```

So it removes a pending callback **by identity**: frees its heap context, clears the slot, and tells
the scheduler which slot freed up. This is the CANCEL half of the scheduler pair (the ADD/schedule half
is `0x9124`). Several earlier reconstructions loosely called `0x90B0` "arm" — functionally it cancels
by callback.

## Verification

- `test.py` drives the real instructions from `0x090B0` in `rv.py`, with provider `+104` and `+92` as
  boundaries, over 20,000 iterations populating the 15 table entries with random callback/context
  pairs and choosing `cb` to hit a present entry 70% of the time. It asserts: the not-found return `1`;
  and, when found, the conditional `provider+104(ctx)` free (only when `ctx != 0`), the cleared
  `table[i]` fields, and the tail `provider+92(gp[166], 1 << i)`. All pass.

Offline static analysis only; no hardware was accessed.
