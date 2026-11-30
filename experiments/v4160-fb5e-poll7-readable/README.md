# 0xFB5E — state-7 poll (companion of 0xFB1E)

Reconstruction of the original v4.1.60 function at image offset `0xFB5E..0xFBA0`. It is the
complement of the `0xFB1E` poll: it keeps re-scheduling itself every 1500 units while the queried
state (`0xA9DE`) is 7, marking `gp[288] = 2`; once the state is no longer 7 it clears `gp[288]` and
cancels the companion poll `0xFB1E`.

## Behavior

`0xFB5E()`:

- `r = sub_a9de()`;
- if `r == 7`: `gp[288] = 2`; `gp[291] = 0`; tail `scheduler_add_9124(&poll7_fb5e, 0, 1500, 0)`;
- else: `gp[288] = 0`; tail `timer_cancel_90b0(&poll_fb1e)`.

## Verification

- `test.py` drives the real instructions from `0xFB5E` in `rv.py` over 20,000 iterations with
  `0xA9DE` (injected `r`), `0x90B0`, and `0x9124` as boundaries. It asserts, for `r == 7`, the
  `gp[288]=2`/`gp[291]=0` writes and the self-reschedule `(0xFB5E, 0, 1500, 0)`; otherwise `gp[288]=0`
  and the cancel of `0xFB1E`. All pass.

Offline static analysis only; no hardware was accessed.
