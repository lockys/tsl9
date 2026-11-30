# 0x1083C — call then reschedule-on-busy

Reconstruction of the original v4.1.60 function at image offset `0x1083C..0x1086E`.

## Behavior

```
r = cb(arg);
if (r != 0) {                      // callee reports still busy
    0x820C(0);                     // notify
    0x9124(&0x107C0, 0, 2000, 0);  // schedule the state-reset handler after 2000 ticks
}
return r;
```

It invokes a caller-supplied callback with `arg`; a non-zero result means "not done yet", so it pings
`0x820C` and schedules the state-reset entry `0x107C0` (`v4160-107c6-*`) 2000 ticks later. The result
is returned either way. The scheduled address is PC-relative (`auipc 0x1085A − 154 = 0x107C0`).

## Verification

- `test.py` drives the real instructions from `0x1083C` in `rv.py`, with the callback (a function
  pointer), `0x820C`, and `0x9124` as boundaries, over 20,000 iterations randomizing `arg` and the
  callback return. It asserts the `cb(arg)` call, the `0x820C(0)` + `0x9124(0x107C0, 0, 2000, 0)`
  pair exactly when the callback returns non-zero, and that the function returns the callback result.
  All pass.

Offline static analysis only; no hardware was accessed.
