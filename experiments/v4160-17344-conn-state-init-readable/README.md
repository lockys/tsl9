# 0x17344 — connection-state (re)init / scheduler

Reconstruction of the original v4.1.60 function at image offset `0x17344..0x173A0`. It is the
tail-call target of `0x173A2` (`0x17344(1, 0)`) and also re-enters itself from `0x173E2`.

## Behavior

Given `(state, notify)`:

1. If `state != 0`, call `0x81AA()` first; if it returns `0`, return `0` immediately (guard failed).
2. Common body: `gp[364] = (byte)state`; call `0x171DE()`; if `notify != 0`, call `0x9792(state)`.
3. If `state != 0`, return (the body only recorded / notified).
4. If `state == 0`, arm the idle path: `prov92(gp[365], 1)`; schedule callback `0x13D48` after 20
   ticks via `0x9124(0x13D48, 0, 20, 0)`; tail-call `0x1061C()` and return `0`.

The scheduled callback `0x13D48` is a PC-relative pointer (`auipc a0,0xffffd; addi a0,a0,-1584`
→ `0x17378 + 0xFFFFD000 − 1584 = 0x13D48`), the same frame handler referenced by `0x172B6`.

## Verification

- `test.py` drives the real instructions from `0x17344` in `rv.py`, with `0x81AA`/`0x171DE`/`0x9792`/
  provider `+92`/`0x9124`/`0x1061C` as boundaries, over 20,000 iterations. It randomizes `state`,
  `notify`, the `0x81AA` return (weighted to hit `0`), the `0x171DE`/`0x9792` returns, and `gp[365]`.
  It compares the ordered event list, the function's exit (plain return vs tail-`0x1061C`), the return
  value, and the `gp[364]` byte against an independent model. The `0x9124` first argument equalling
  `0x13D48` validates the auipc/addi pointer. All pass.

Offline static analysis only; no hardware was accessed.
