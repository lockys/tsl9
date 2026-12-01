# 0xAAD8 / 0xAAE2 / 0xAAF2 / 0xAB02 — flag-clear / notify leaves

Reconstruction of four small leaf handlers that clear a status flag and (except 0xAAD8)
tail into an event-dispatch or command-latch entry.

## Behavior

- **`0xAAD8()`** — `[0x2000BEE2] = 0` (pure flag clear).
- **`0xAAE2()`** — `[0x2000BEE6] = 0; tail 0x167A6(156)` (clear + dispatch event 156).
- **`0xAAF2()`** — `[0x2000BEE4] = 0; tail 0x167A6(154)` (clear + dispatch event 154).
- **`0xAB02()`** — `tail 0xB6F4(13)` (latch command 13).

`0x167A6` is the event-dispatch entry (event code in a0); `0xB6F4` is the command-latch entry.

## Verification

- `test.py` drives the real instructions in `rv.py` (10,000 total cases):
  - `0xAAD8` (3,000) — random nonzero seed; asserts `[0x2000BEE2]` becomes 0 and returns;
  - `0xAAE2` (3,000) — `0x167A6` as stop; asserts `[0x2000BEE6]==0` and tail code 156;
  - `0xAAF2` (3,000) — `0x167A6` as stop; asserts `[0x2000BEE4]==0` and tail code 154;
  - `0xAB02` (1,000) — `0xB6F4` as stop; asserts tail code 13.
  - All pass.

Offline static analysis only; no hardware was accessed.
