# 0xE220 case 1 (0xEB3A) + 0xFE08 — thunks

Reconstruction of the trivial case-1 body of the main dispatcher `0xE220` and the scheduler-callback
thunk `0xFE08` (the 200-unit callback armed by `0xE220` case 4).

## Behavior

- **`0xEB3A` (0xE220 case 1)** — tail `sub_155d0(255)`.
- **`0xFE08()`** — `r = sub_a9de()`; tail `sub_fdf6(r == 0 ? 1 : 0)`.

## Verification

- `0xEB3A` — 5,000 iterations entering at the case target in `rv.py`; `0x155D0` as a stop; asserts
  the tail arg `255`.
- `0xFE08` — 10,000 iterations with `0xA9DE` (injected `r`) and `0xFDF6` as boundaries; asserts the
  tail arg equals `(r == 0) ? 1 : 0`.
- All pass.

Offline static analysis only; no hardware was accessed.
