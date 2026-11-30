# 0x107C0 / 0x107C6 / 0x10816 — bounded-retry helper + schedulers

Reconstruction of three helpers (image offsets `0x107C0`, `0x107C6`, `0x10816`) around the connection
state machine `0x1074C`.

## Behavior

- **`0x107C0()`** — `0x1074C(0)` (state-change to 0; the handler `0x1070A` arms it).
- **`0x107C6(counter, limit, state, cb, cb_arg)`** — a bounded retry:
  ```
  r = cb(cb_arg);
  if (r == 0) { *counter = 0; return; }                 // callee reports done -> reset
  inc = (*counter + 1) & 0xFF;
  if (inc >= limit) { *counter = 0; 0x820C(0); 0x1074C(state); }  // exhausted -> give up (tail)
  else *counter = inc;                                  // keep retrying
  ```
- **`0x10816(secs)`** — `[0x2000BFB8] = 1`; schedule `0x1061C` after `max(secs, 1) * 1000` ticks
  (`0x1061C` clears that same flag and re-arms; the scheduled address is `auipc 0x10830 − 532`).

## Verification

- `test.py` drives the real instructions in `rv.py`:
  - `0x107C0`: asserts the tail `0x1074C(0)`.
  - `0x107C6`: 20,000 iterations over a function-pointer boundary `cb`, randomizing the counter,
    limit, state, callback arg, and callback return. It asserts the `cb(cb_arg)` call, and the three
    outcomes — reset on `r == 0`, keep-counting on `inc < limit`, and the exhausted path
    (`0x820C(0)` + tail `0x1074C(state)`) on `inc >= limit` — plus the final counter byte.
  - `0x10816`: for several `secs`, asserts `[0x2000BFB8] = 1` and the schedule
    `0x9124(0x1061C, 0, max(secs,1)*1000, 0)`.
  All pass.

Offline static analysis only; no hardware was accessed.
