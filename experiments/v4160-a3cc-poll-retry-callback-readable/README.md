# 0xA3CC — self-rescheduling poll/retry callback

Reconstruction of the timer callback armed/cancelled by the `0xA664`/`0xA6AA` guard pair and
by `0xAC0A`. Each tick it samples two measurements, checks the connection gate/sub-state, and
either launches the connection-mode action (`0xAC0A`) or bumps a retry counter, rescheduling
itself up to 30 ticks before giving up.

## Behavior

```
ok = 0;
if (meas_10402() > 34) ok = (meas_10556() < 61);

if (gate_abf2() == 0 || state_ab5e() == 2) {     // eligible window (short-circuit: ab5e
    if (ok) {                                    //   only read when gate != 0)
        [0x2000BED1] = 1;
        if (retry_a38e()) tail AC0A(1);          // launch connection-mode action
        return;
    }
}
// bump retry counter
c = ([0x2000BED2] + 1) & 0xFF;
[0x2000BED2] = c;
if (c <= 29) tail sched_add_9124(&0xA3CC, 0, 1000, 0);   // retry in 1000 ticks
else { [0x2000BED2] = 0; [0x2000BED1] = 1; tail sched_cancel_90b0(&0xA3CC); }  // give up
```

Helpers: `0x10402`/`0x10556` measurements, `0xABF2` gate getter `[0x2000BEE0]`, `0xAB5E` state
getter `[0x2000BEE9]`, `0xA38E` retry-decision predicate, `0xAC0A` connection-mode action.
`[0x2000BED1]` guard flag, `[0x2000BED2]` retry counter. The scheduler callback is the
function itself (`0xA3CC`), confirming the arm/cancel relationship with `0xA664`/`0xA6AA`.

## Verification

- `test.py` drives the real instructions in `rv.py` (60,000 cases) with boundary injection at
  all five helper calls and terminal `0xAC0A`/`0x9124`/`0x90B0`/DONE. A Python reference model
  checks, for random measurements/gate/state/retry/counter/guard: the `[0x2000BED1]` and
  `[0x2000BED2]` end values, the exact terminal (action tail `AC0A(1)`, early return,
  reschedule `add(&self,0,1000,0)`, or give-up `cancel(&self)`), and the two short-circuit
  invariants (`0x10556` sampled only when `0x10402 > 34`; `0xAB5E` only when gate != 0).
  All pass.

Offline static analysis only; no hardware was accessed.
