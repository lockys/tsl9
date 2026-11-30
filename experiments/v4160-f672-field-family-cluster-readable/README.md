# 0xF672 / 0xF67E / 0xF6B0 / 0xF6E2 / 0xF714 / 0xF688 — characteristic-field family

Reconstruction of six members of the `0xF6xx` characteristic-field family: per-field state getters,
one setter, and one representative field adapter that tail-calls the shared change handler `0xF47E`
(reconstructed separately). The field state bytes form a block around `0x2000BF98`.

## Behavior

- **`0xF672(v)`** — `[0x2000BF98] = v`; tail `sub_9792()`.
- **`0xF67E()`** — return `[0x2000BF98]`.
- **`0xF6B0()`** — return `[0x2000BF9D]`.
- **`0xF6E2()`** — return `[0x2000BF9F]`.
- **`0xF714()`** — return `[0x2000BFA2]`.
- **`0xF688(newval, notify)`** — tail `field_change_handler_f47e(flagptr=0x2000BFA1,
  stateptr=0x2000BF9D, newval, notify, mode=[0x2000BF9F], cb=0xF4D0)`.

## Verification

- `test.py` drives the real instructions in `rv.py` (35,000 total cases):
  - the four getters (5,000 iterations ×4) — assert the returned byte equals the seeded state byte;
  - `0xF672` (5,000) — `0x9792` as a tail stop; asserts the write and the tail;
  - `0xF688` (10,000) — `0xF47E` as a tail stop; asserts the six forwarded arguments
    `(0x2000BFA1, 0x2000BF9D, newval, notify, [0x2000BF9F], 0xF4D0)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
