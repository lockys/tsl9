# 0x197BE — fixed lifecycle-wrapper sequence

Reconstruction of the original v4.1.60 function at image offset `0x197BE..0x197EE`.

## Behavior

Given a handle (`a0`) and a parameter (`a2`), it runs a fixed five-step sub-call sequence and
always returns `0`. The incoming `a1` is forwarded only to the first step (the code never
re-materializes it), while the handle is reused for steps 1–3 and the parameter for step 3:

```
0x18E98(handle, a1)
0x18EC4(handle)
0x18EF2(handle, param)
0x18EB6()
0x19764(1)
return 0
```

This matches a lifecycle/teardown wrapper: it pokes an object through several stages (steps keyed
by `handle`), passes one caller parameter into the middle stage, then issues a trailing
`0x19764(1)` notify before returning success.

## Verification

- `test.py` drives the real instructions from `0x197BE` in `rv.py`, intercepting each of the five
  sub-calls as a boundary and recording the ordered `(callee, args)` events across 20,000 fully
  randomized `(handle, a1, param)` triples. Each sub-call returns a fresh random value to confirm
  the wrapper ignores return values. It asserts the exact event list
  `[c1(handle,a1), c2(handle), c3(handle,param), c4(), c5(1)]` and a final return of `0`. All pass.

Offline static analysis only; no hardware was accessed.
