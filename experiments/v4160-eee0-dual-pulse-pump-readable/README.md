# 0xEEE0 — dual-pulse notification pump

Reconstruction of the original v4.1.60 function at image offset `0xEEE0..0xEF6A`. This is the
dual-pulse notification pump variant launched by `0xF016`. When invoked to run (`a0 == 0`) it sends
one notification, schedules a trailing one-shot send, decrements the repeat counter and reschedules
itself; when invoked to stop (`a0 != 0`) it clears the active flag. The scheduler passes the `ctx`
argument back as `a0` on the next firing, so the last pulse (which schedules itself with `ctx = 1`)
causes the next invocation to take the stop path.

## Behavior

`0xEEE0(a0)`:

- if `a0 != 0`: `*active2_ptr_bd46() = 0` (clear `[0x2000BF11]`); return;
- else:
  - `[0x2000BF8C] = 0`; `send_edf2()`;
  - `s0 = [0x2000BF8D] ? 11 : 50`; `scheduler_add_9124(&send_edf2, 0, s0, 0)` (trailing send);
  - `c = ([0x2000BF8E] - 1) & 0xFF`; `[0x2000BF8E] = c`;
  - if `c != 0`: tail `scheduler_add_9124(&self, 0, [0x2000BF8D] ? 100 : 200, 0)`;
  - else: tail `scheduler_add_9124(&self, 0, s0, 1)` (last pulse, `ctx = 1`).

## Verification

- `test.py` drives the real instructions from `0xEEE0` in `rv.py` over 40,000 iterations with
  `0xEDF2` and `0x9124` as boundaries (`0xBD46` returns `&[0x2000BF11]`). The scheduled callback
  addresses are recorded from the registers (not assumed). For random `a0`, `[0x2000BF8C]`,
  `[0x2000BF8D]`, `[0x2000BF8E]`, it asserts the full ordered event list (`send`, trailing
  `sched(0xEDF2,0,s0,0)`, and the self-reschedule with the correct delay/ctx) and the memory writes
  (`[0x2000BF8C]=0`, decremented `[0x2000BF8E]`, or `[0x2000BF11]=0` on the stop path). All pass.

Offline static analysis only; no hardware was accessed.
