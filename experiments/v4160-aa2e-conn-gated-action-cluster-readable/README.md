# 0xAA2E / 0xAA60 / 0xAAA0 — connection-gated action trio

Reconstruction of a symmetric connection-gated action family: an immediate action, a timer
arm, and a timer cancel around the same 1000-tick timer.

## Gate

All three proceed only when a connection is active and in the eligible link state:

```
conn = *(uint8_t**)(gp + 84);
proceed if (conn != 0 && (conn[4] & 0x10));
```

## Behavior

- **`0xAA2E()`** — `if (query_8202() && !guard_8440()) dispatch_17344(1, 0);`
  Also serves as the timer callback armed/cancelled by the other two.
- **`0xAA60()`** — `if (!guard_8440()) { sched_add_9124(&0xAA2E, 1, 1000, 0); dispatch_17344(1, 0); }`
- **`0xAAA0()`** — `if (guard_8440()) { sched_cancel_90b0(&0xAA2E); dispatch_17344(0, 0); }`

Helpers: `0x8202` state-query predicate, `0x8440` hold-off guard predicate,
`0x9124` scheduler add, `0x90B0` scheduler cancel, `0x17344` state-transition dispatch (tail).

## Verification

- `test.py` drives the real instructions in `rv.py` with boundary injection at each helper
  call (`0x8202`/`0x8440`/`0x9124`/`0x90B0`) and treats the `0x17344` tail as terminal.
  11 path-coverage cases assert, for every branch: the exact sequence of boundary calls,
  the scheduler args (`&0xAA2E, flag=1, delay=1000, ctx=0`), and the dispatch args
  (`(1,0)` for arm/fire, `(0,0)` for cancel). All pass.

Offline static analysis only; no hardware was accessed.
