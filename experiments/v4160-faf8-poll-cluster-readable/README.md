# 0xFAF8 / 0xFAFE / 0xFB0C / 0xFB1E — gp[284..] field helpers + poll

Reconstruction of accessors/reset for the `gp[284..286]` field block plus a self-rescheduling
1500-unit poll.

## Behavior

- **`0xFAF8(a0)`** — `gp[284] = a0`.
- **`0xFAFE()`** — `gp[286] = gp[285]` (snapshot current → previous).
- **`0xFB0C()`** — tail `provider+72(&gp[284], 0, 3)` (zero the 3-byte block).
- **`0xFB1E()`** — `r = sub_a9de()`; if `r == 1 || r == 7` tail `timer_cancel_90b0(&cb_fb5e)`; else
  `gp[288] = 1` and tail `scheduler_add_9124(&poll_fb1e, 0, 1500, 0)` (re-poll).

## Verification

- `test.py` drives the real instructions in `rv.py` (25,000 total cases):
  - `0xFAF8` (5,000), `0xFAFE` (5,000), `0xFB0C` (5,000) — assert the write / snapshot / zero-fill
    tail args.
  - `0xFB1E` (10,000) — `0xA9DE` (injected `r`), `0x90B0`, `0x9124` as boundaries; asserts the cancel
    of `0xFB5E` when `r ∈ {1,7}`, else `gp[288]=1` and the self-reschedule `(0xFB1E, 0, 1500, 0)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
