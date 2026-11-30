# 0x901A — timer-fire dispatcher

Reconstruction of the original v4.1.60 function at image offset `0x901A..0x9078`. It fires pending
software timers from the 15-entry timer table at `0x2000BE08` (stride 12) — the same table the add
(`0x09124`) and cancel (`0x090B0`) routines manage. Given a pending-timer bitmask, it services the
**lowest set bit**, auto-removing one-shot entries before invoking the callback, and returns the mask
with that one bit cleared (callers loop until it returns 0). The first argument is unused.

Entry layout: `{ uint8 flag@0, void(*cb)(void*)@4, void *ctx@8 }`. `flag == 0` marks a one-shot timer
(removed on fire); `flag != 0` marks a periodic timer (kept).

## Behavior

`0x901A(unused, pending)`:

- for `i = 0 .. 14`: if bit `i` of `pending` is set:
  - `e = table[i]`; if `e.cb != 0`:
    - read `ctx = e.ctx`; if `e.flag == 0`, clear `e.cb = 0` and `e.ctx = 0` (one-shot removal);
    - call `e.cb(ctx)`;
  - return `(pending ^ (1 << i)) & 0xFFFF`.
- if no bit in 0..14 is set: return 0.

## Verification

- `test.py` drives the real instructions from `0x901A` in `rv.py` over 20,000 iterations with the
  timer callback as a boundary (an even stub address so the `jalr` low-bit clear lands on it). For
  random 16-bit masks and 15 randomly-populated entries (each with random flag, present/absent
  callback, and ctx), it asserts: the return value, the callback's `ctx` argument, and the fired
  entry's post-state (cleared `cb`/`ctx` for one-shot, unchanged for periodic). All pass.

Offline static analysis only; no hardware was accessed.
