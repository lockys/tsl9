# 0x1016E — deferred-work pump

Reconstruction of the original v4.1.60 function at image offset `0x1016E..0x101DC`.

## Behavior

A deferred-work drain. If the system reports busy it reschedules itself; otherwise it services four
pending-work flags, clearing each before dispatching its handler:

```
if (0xB6A8() != 0) {                       // busy
    0x9124(&0x1016E, 0, 100, 0);           // reschedule self in 100 ticks
    return;
}
if (gp[304]) { gp[304] = 0; 0xBD6E(); }
if (gp[305]) { gp[305] = 0; 0xCC8C(0, 0); }
if (gp[306]) { gp[306] = 0; 0xF688(0, 0); }
if (gp[307]) { gp[307] = 0; 0xF6BA(0, 0); }  // tail call
```

Each flag is cleared *before* its handler runs (so a handler re-raising its flag queues another pass),
and the last dispatch is a tail call. The self pointer is PC-relative (`auipc 0x10182 − 20 = 0x1016E`),
so when busy it re-arms itself on the 100-tick timer.

## Verification

- `test.py` drives the real instructions from `0x1016E` in `rv.py`, with `0xB6A8`/`0x9124`/`0xBD6E`/
  `0xCC8C`/`0xF688`/`0xF6BA` as boundaries, over 20,000 iterations randomizing the busy return and the
  four flag bytes (each 0 or set). It asserts the ordered event list — the reschedule
  `0x9124(0x1016E,0,100,0)` on busy, or the subset of `{bd6e, cc8c(0,0), f688(0,0), f6ba(0,0)}`
  matching the set flags — and that exactly the dispatched flags are cleared. All pass.

Offline static analysis only; no hardware was accessed.
