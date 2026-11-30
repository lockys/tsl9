# 0x181A0 — self-rescheduling retry callback

Reconstruction of the original v4.1.60 function at image offset `0x181A0..0x181C2`. This is the
callback that `0x181D0` schedules via `0x9124(0x181A0, 1, 50, 0)`.

## Behavior

```
if (0xB664() != 0) return;   # awaited condition satisfied: stop
0x90B0(&0x181A0);            # re-arm this same callback
0x18110();                  # tail call
```

A classic poll-and-retry timer body: each firing checks `0xB664()`; while it is still zero the
callback re-arms itself (`0x90B0` with its own address) and pokes `0x18110`. The self pointer is
PC-relative (`auipc a0,0; addi a0,a0,-10` → `0x181AA − 10 = 0x181A0`).

## Verification

- `test.py` drives the real instructions from `0x181A0` in `rv.py`, with `0xB664`/`0x90B0`/`0x18110`
  as boundaries, over 20,000 iterations with the `0xB664` return weighted to hit `0`. It asserts:
  - `0xB664() != 0` → a plain return after only the `b664` event;
  - `0xB664() == 0` → events `[b664, 90b0(0x181A0), 18110]` and exit via the `0x18110` tail call.
  The `0x90B0` argument equalling `0x181A0` validates the auipc/addi self pointer. All pass.

Offline static analysis only; no hardware was accessed.
