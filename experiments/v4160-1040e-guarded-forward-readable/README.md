# 0x1040E — three-condition guarded forward

Reconstruction of the original v4.1.60 function at image offset `0x1040E..0x1043E`.

## Behavior

Forwards its argument to `0x167A6` only when a short-circuiting chain of three checks all pass:

```
if (0x828C() != 0 && 0xD052() == 4 && 0x8202() == 0)
    return 0x167A6(arg);   // tail call
else
    return;
```

The original value in `a0` is saved in `s0` and restored before the tail call, so `0x167A6` receives
the caller's argument. `0xD052()` and `0x8202()` are only evaluated if the preceding check passed
(the firmware branches to the common return on the first failure).

## Verification

- `test.py` drives the real instructions from `0x1040E` in `rv.py`, with `0x828C`/`0xD052`/`0x8202`/
  `0x167A6` as boundaries, over 20,000 iterations randomizing the argument and each check's return
  (`0xD052` weighted to hit `4`, the others `0`). It asserts the short-circuit event sequence and that
  the tail call `0x167A6(arg)` happens exactly when all three conditions hold. All pass.

Offline static analysis only; no hardware was accessed.
