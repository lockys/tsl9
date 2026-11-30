# 0xE20C — periodic-maintenance scheduler thunk

Reconstruction of the original v4.1.60 function at image offset `0xE20C..0xE21E`. A scheduler thunk
that arms the 1-second periodic maintenance task `0xE0BA` — the dispatcher that polls all the
connection / characteristic state-change handlers each pass (and re-arms itself, giving a 1 Hz
maintenance tick).

## Behavior

`0xE20C()`: tail `scheduler_add_9124(&periodic_maint_e0ba, 0, 1000, 0)`.

## Verification

- `test.py` drives the real instructions from `0xE20C` in `rv.py` over 5,000 iterations with
  `0x9124` as a terminal stop; it asserts the tail-call arguments `(0xE0BA, 0, 1000, 0)`. All pass.

Offline static analysis only; no hardware was accessed.
