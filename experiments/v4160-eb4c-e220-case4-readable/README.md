# 0xE220 case 4 (0xEB4C) — dispatcher case-4 handler

Reconstruction of the original v4.1.60 case-4 body of the main dispatcher `0xE220`, at image offset
`0xEB4C..0xEBA8` (reached via the jump table for index 4). It runs a common pre-step
(`0x155D0(255)`) and then branches on the dispatcher's sub-code `s0` (the original `a0`).

## Behavior

`case4(s0)`:

- `pre_155d0(255)`;
- `s0 == 55`: tail `scheduler_add_9124(&cb_fe08, 0, 200, 0)`;
- `s0 == 56`: `cleanup_c364()`; tail `dispatch_167a6(64)`;
- `s0 == 68`: `notify_ccc2()`; tail `dispatch_167a6(74)`;
- otherwise: tail `shared_e736()` (the handler's shared tail, out of scope here).

## Verification

- `test.py` enters at `0xEB4C` in `rv.py` with the dispatcher's saved `s0` pre-set, over 20,000
  iterations with `0x155D0`, `0x9124`, `0xC364`, `0xCCC2`, `0x167A6`, `0xE736` as boundaries. `s0` is
  biased to `{55, 56, 68}` and their neighbours. Each case's terminal (the exact tail / shared
  `0xE736`) and the pre-step `155d0(255)` + per-case sub-calls are compared against the model. All
  pass. (The late register restores are dead before the tail calls, so entering mid-frame is sound.)

Offline static analysis only; no hardware was accessed.
