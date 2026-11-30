# 0x173EE — connection teardown

Reconstruction of the original v4.1.60 function at image offset `0x173EE..0x17440` (entry `0x173EE`
loads provider slot +92; `0x173F4` is the prologue).

## Behavior

Tears down the connection state struct at RAM `0x2000C7A0`:

```
provider+92([0x2000C7A0].byte, 2);   # notify with the connection id and reason code 2
[0x2000C7A8].byte = 0;               # clear two flag bytes
[0x2000C7A9].byte = 0;
cb = [0x2000C7A4].word;              # pending completion callback
if (cb != 0) { [0x2000C7A4] = 0; cb(handle); }   # clear, then tail-call
else return;
```

The `0x2000C7A0` struct is the connection-state block seen elsewhere (`0x17574` writes it); this
routine notifies the provider of the disconnect (reason `2`), clears the active flags, and fires any
registered completion callback exactly once (clearing the slot first so it cannot re-fire). The global
addresses are PC-relative (`auipc …,0x1FFF5` → base `= pc + 0x1FFF5000`).

## Verification

- `test.py` drives the real instructions from `0x173EE` in `rv.py`, with provider `+92` and the
  completion callback as boundaries, over 20,000 iterations randomizing the handle, the id byte, the
  callback pointer (0 or a fixed address), and the two flag bytes. It asserts the `provider+92(id, 2)`
  call, the zeroing of `0x2000C7A8`/`0x2000C7A9`, and — when the callback is non-null — the callback
  invoked with `handle`, the callback slot `0x2000C7A4` cleared beforehand, and exit via the tail
  call; with a null callback, a plain return. All pass.

Offline static analysis only; no hardware was accessed.
