# 0xF750 / 0xF796 — characteristic-field clear adapters

Reconstruction of two members of the characteristic-field follow-up family. They share an identical
structure (differing only in which state byte they write): record the new value into the field state
byte, rebuild the packet (`0xF1C2` over the state block `0x2000C1D0`), and, if the notify flag is
set, re-notify via `0x9792`.

## Behavior

- **`0xF750(v, notify)`** — `[0x2000BF9C] = v`; `f1c2(0x2000C1D0, 1)`; if `notify` tail `sub_9792(v)`.
- **`0xF796(v, notify)`** — `[0x2000BF9B] = v`; `f1c2(0x2000C1D0, 1)`; if `notify` tail `sub_9792(v)`.

## Verification

- `test.py` drives the real instructions in `rv.py` over 15,000 iterations ×2 (30,000 cases) with
  `0xF1C2` and `0x9792` as boundaries. For random `v`/`notify` it asserts the written state byte, the
  `f1c2(0x2000C1D0, 1)` call, and the conditional tail `9792(v)`. All pass.

Offline static analysis only; no hardware was accessed.
