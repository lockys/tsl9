# 0x9B4E — start PA1 drive

Reconstruction of the "start PA1 drive" entry that completes the GPIOA PA1 cluster
(`0x9AE4`/`0x9AF0`/`0x9B02`/`0x9B36`).

## Behavior

```
0x9B4E():
  [gp+168] = 0;                                   // release drive latch
  conn = *(void**)(gp+84);
  if (conn[3] & 16) sched_add_9124(&0x9AD2, 0, 5000, 0);  // arm 5000-tick toggle timer
  gpio_cfg_9a24(0x40010800, 2, 16);               // configure GPIOA PA1
  tail 0x9AF0();                                  // set PA1
```

`0x9124` scheduler add, `0x9A24` GPIO pin configure, `0x9AF0` PA1 set, callback `0x9AD2`.

## Verification

- `test.py` drives the real instructions in `rv.py` (20,000 cases) with boundary injection at
  `0x9124` and `0x9A24`, letting the `0x9AF0` tail run natively. Random `conn[3]` asserts:
  `[gp+168]` cleared; the boundary sequence (`sched_add(&0x9AD2, 0, 5000, 0)` present iff
  `conn[3] & 16`, then `gpio_cfg(0x40010800, 2, 16)`); and that the `0x9AF0` tail set PA1
  (`BSRR == 2`). All pass.

Offline static analysis only; no hardware was accessed.
