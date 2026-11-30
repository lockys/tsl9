# 0xA2EE — BLE event dispatcher

Reconstruction of the original v4.1.60 function at image offset `0xA2EE..0xA37A`. It reads a state
selector (`0x829E`); for the non-`1` state it forwards to `0x10816`; for state `1` it reads the
connection role (`0x81DE`) and, per role bits, runs the connection command dispatcher (`0xA204`)
and/or arms a periodic-poll timer (callback `0x9F74`, delay `s0 * 1000`) when the link is ready.
`conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xA2EE(s0)`:

- `state = 0x829E()`; if `state != 1`: tail `0x10816(s0)`.
- else `role = 0x81DE()`:
  - if `role & 1`: call `0xA204(s0)`;
  - if `role & 2`: if `0x821E(2) != 0` **and** `s0 != 0` **and** `(conn[3] & 15) != 15`:
    `gp[176] = (gp[176] + 1) & 3`; `gp[175] = 1`; tail
    `scheduler_add_9124(&0x9F74, 0, s0 * 1000, 0)`. Otherwise return.

## Verification

- `test.py` drives the real instructions from `0xA2EE` in `rv.py` over **60,000 iterations** with
  `0x829E` / `0x81DE` / `0xA204` / `0x821E` as injected boundaries and `0x10816` / `0x9124` as
  terminal stops. Every input is fuzzed (`s0`, state, role, readiness, `gp[176]`, `conn[3]`). Each
  case's terminal (ret / `10816(s0)` / `9124(0x9F74, 0, s0*1000, 0)`), whether `0xA204` was called,
  the `0x821E` argument, and the final `gp[175]`/`gp[176]` bytes are compared against an independent
  model. All pass.

Offline static analysis only; no hardware was accessed.
