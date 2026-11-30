# 0xF058 — notification pulse toggle

Reconstruction of the original v4.1.60 function at image offset `0xF058..0xF0AE`. A simple
notification-pulse toggle that schedules/cancels the one-shot send `0xEDF2` directly. Start
(`a0 != 0`) schedules a periodic send whose interval depends on the connection role (`conn[3] >> 6`);
stop (`a0 == 0`) cancels the scheduled send, forces the sequence bit, and sends a final notification.
`conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xF058(a0)`:

- if `a0 != 0`: `hi = conn[3] >> 6`; `delay = (hi == 1) ? 25 : (hi == 3) ? 40 : 32`; tail
  `scheduler_add_9124(&send_edf2, 1, delay, 0)`.
- else: `timer_cancel_90b0(&send_edf2)`; `[0x2000BF8C] = 1`; tail `send_edf2()`.

## Verification

- `test.py` drives the real instructions from `0xF058` in `rv.py` over 30,000 iterations with
  `0x9124`, `0x90B0`, and `0xEDF2` as boundaries. For random `a0` and `conn[3]` it asserts: on start,
  the exact `sched(0xEDF2, 1, delay, 0)` with the role-selected interval; on stop, the ordered
  `[cancel(0xEDF2), send]` and `[0x2000BF8C] = 1`. All pass.

Offline static analysis only; no hardware was accessed.
