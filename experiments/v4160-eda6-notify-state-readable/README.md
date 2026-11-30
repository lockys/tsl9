# 0xEDA6 — notification-subscription state handler

Reconstruction of the original v4.1.60 function at image offset `0xEDA6..0xEDF0`. It latches the
requested subscription flag at `gp[266]` and, when the connection permits (`conn[8] & 32`) and the
state actually changes, enables or disables the notification stream via `0xCC78` (with `0xCC82` as a
readiness query on enable). `conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xEDA6(sub)`:

- if `gp[266] == sub` return (no change);
- `gp[266] = sub`;
- if `(conn[8] & 32) == 0` return (feature not permitted on this link);
- if `sub != 0`: `gp[265] = (query_cc82() ^ 1) & 0xFF`; if `gp[265] == 0` return; else tail
  `stream_cc78(1)` (enable);
- else (`sub == 0`): if `gp[265] != 0` tail `stream_cc78(0)` (disable); else return.

## Verification

- `test.py` drives the real instructions from `0xEDA6` in `rv.py` over 40,000 iterations with
  `0xCC82` (injected) and `0xCC78` (terminal) as boundaries. Inputs fuzz `sub`, `gp[266]`, `conn[8]`,
  `gp[265]`, and the `0xCC82` return. Each case's terminal (ret / `cc78(0|1)`) and the final
  `gp[266]`/`gp[265]` bytes are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
