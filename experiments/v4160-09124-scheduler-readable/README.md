# 0x09124 — scheduler ADD / REPLACE

Reconstruction of the original v4.1.60 function at image offset `0x09124..` — the scheduler
add/replace primitive, pair of the cancel `0x090B0` (`v4160-090b0-*`). It manages the same 15-entry
timer table at RAM `0x2000BE08`. Arguments: `(cb, flag, delay_ticks, ctx)`.

## Behavior (two primary paths)

- **Immediate add** — `delay == 0` and a free slot (`cb == 0`) exists:
  ```
  entry[i] = { .flag = 0, .cb = cb, .ctx = ctx };
  provider+80(gp[166], 1 << i);        // notify: slot i added to the immediate queue (tail)
  ```
- **Delayed replace** — `delay != 0` and an entry with the same `cb` exists (with `flag != 0`):
  ```
  if (entry[j].ctx != 0) provider+104(entry[j].ctx);   // free the old context
  entry[j].flag = (uint8)flag;  entry[j].ctx = ctx;
  provider+556(gp[166], 1 << j, delay * 1000 / 625);   // arm a timer; delay converted (×1000/625)
  ```

The `delay * 1000 / 625` conversion turns the caller's millisecond-ish delay into hardware ticks (the
same scale factor `0x171DE` uses). `provider+80` enqueues an immediate callback; `provider+556` arms a
delayed one.

## Verification

- `test.py` drives the real instructions from `0x09124` in `rv.py`, with provider `+104`/`+80`/`+556`
  as boundaries, over 20,000 iterations (10,000 per path): it populates the 15-entry table so the
  intended path is taken, and randomizes `cb`, `flag`, `delay`, `ctx`, and the existing entries. It
  asserts — for the immediate path — the free-slot write and `provider+80(gp[166], 1 << i)`; and — for
  the delayed path — the conditional old-context free, the `flag`/`ctx` writes, and
  `provider+556(gp[166], 1 << j, delay*1000/625)`. All pass.
- **Scope**: the no-free-slot and no-matching-cb fall-through sub-paths (and the `flag == 0` replace
  variant) are transcribed structurally from the disassembly and not differentially tested here.

Offline static analysis only; no hardware was accessed.
