# 0xC35A / 0xC364 / 0xC3AC — pump cleanup + tone profile

Reconstruction of a getter, a multi-pump cleanup routine, and a tone-profile loader.

## Behavior

- **`0xC35A()`** — return `(uint8)[0x2000BF12]`.
- **`0xC364()`** — multi-pump cleanup: if `[0x2000BF10] != 0` call `pump_start_mode_ef76(0)` (restart
  the EE30 pulse pump); if `[0x2000BF12] != 0` call `sub_bd6e(0)`; if `[0x2000BF13] != 0` set
  `[0x2000BF13] = 0`.
- **`0xC3AC()`** — `[0x2000BF0E] = 50`; tail `profile_apply_9454(1)` (load a tone profile).

## Verification

- `test.py` drives the real instructions in `rv.py` (30,000 total cases):
  - `0xC35A` (5,000) — asserts the returned byte.
  - `0xC364` (20,000) — `0xEF76`/`0xBD6E` as boundaries; for random state bytes asserts the
    conditional calls (`ef76(0)` / `bd6e(0)`) in order and that `[0x2000BF13]` is cleared iff it was
    non-zero.
  - `0xC3AC` (5,000) — `0x9454` as a tail stop; asserts `[0x2000BF0E] = 50` and the tail arg `1`.
  - All pass.

Offline static analysis only; no hardware was accessed.
