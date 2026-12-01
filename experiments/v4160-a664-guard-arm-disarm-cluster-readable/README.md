# 0xA664 / 0xA6AA — guard-flag arm / disarm pair

Reconstruction of a symmetric guard-flag arm/disarm pair over the byte `[0x2000BED1]` (the same
presence byte returned by `0xA968`). Both cancel the `0xA3CC` scheduler timer and hand off to
the deferred-work entry `0x13D48(0)`. `conn = *(void**)(gp+84)`; `conn[4]` carries link bits.

## Behavior

- **`0xA664()`** — arm (enter guarded state once):
  ```
  f = conn[4];
  if ((f & 6) == 0) return;                   // link not in required sub-state
  if (((f & 32) | [0x2000BED1]) != 0) return; // bit5 busy, or already armed
  [0x2000BED1] = 1;
  sched_cancel_90b0(&0xA3CC);
  tail 0x13D48(0);
  ```
- **`0xA6AA()`** — disarm (leave guarded state):
  ```
  if ([0x2000BED1] == 0) return;
  [0x2000BED1] = 0;
  sched_cancel_90b0(&0xA3CC);
  tail 0x13D48(0);
  ```

## Verification

- `test.py` drives the real instructions in `rv.py` (40,000 total cases) with boundary
  injection at `0x90B0` (cancel), terminal `0x13D48`/DONE:
  - `0xA664` (25,000) — random `conn[4]` and gate byte; asserts the two guard early-returns
    (flag preserved, no cancel), and on the accepted path: `[0x2000BED1]` becomes 1, a single
    `cancel(&0xA3CC)`, and the `0x13D48(0)` tail;
  - `0xA6AA` (15,000) — random gate byte; asserts the not-armed early return and, when armed,
    `[0x2000BED1]` becomes 0, `cancel(&0xA3CC)`, and the `0x13D48(0)` tail.
  - All pass.

Offline static analysis only; no hardware was accessed.
