# 0xEE30 — notification pulse pump

Reconstruction of the original v4.1.60 function at image offset `0xEE30..0xEE98`. It sends one
notification (`0xEDF2`), then either finishes the pulse sequence (when the index reaches the count)
or re-schedules itself with a table-driven inter-pulse delay. The pulse index lives at `0x2000BF84`,
the pulse count at `0x2000BF86`, and a pointer to the `uint16` delay table at `0x2000BF88`.

## Behavior

`0xEE30()`:

- `send_edf2()`;
- `A = [0x2000BF84]`; `B = [0x2000BF86]`;
- if `A >= B`: `[0x2000BF86] = 0`; `*bd50_ptr() = 0` (clear the active flag at `0x2000BF10`) —
  sequence complete;
- else: `delay = ((uint16*)[0x2000BF88])[A]`; `scheduler_add_9124(&0xEE30, 0, delay, 0)` — schedule
  the next pulse;
- `[0x2000BF84] = (uint16)(A + 1)` — advance the pulse index.

## Verification

- `test.py` drives the real instructions from `0xEE30` in `rv.py` over 30,000 iterations with
  `0xEDF2` and `0x9124` as boundaries (and `0xBD50` running natively to return `&[0x2000BF10]`).
  Inputs fuzz `A`/`B` (biased to the `A==B`, `A==B±1` boundaries) and the delay table. Each case's
  event list (`send` always; `sched(0xEE30, 0, delays[A], 0)` iff `A < B`), the advanced index, the
  cleared count, and the active flag are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
