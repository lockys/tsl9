# 0x1069E / 0x106C0 (+0x106E0) / 0x106E8 — small helpers

Reconstruction of three small helpers (image offsets `0x1069E`, `0x106C0`/`0x106E0`, `0x106E8`).

## Behavior

- **`0x1069E(ptr)`** — return `(ptr[10] == 0xED00(ptr, 7)) ? 1 : 0`: compares a frame byte against a
  value computed by `0xED00`.
- **`0x106C0(code)`** — if `(int8_t)struct[8] >= 0` (sign bit clear, `struct = *(gp+84)`), tail-call
  `0xEBAC(code, 82, &0x2000BFBC)`; otherwise return.
- **`0x106E0()`** — convenience entry: `0x106C0(82)`.
- **`0x106E8()`** — if `0x828C() == 0`, increment the counter byte `[0x2000BFB4]`.

## Verification

- `test.py` drives the real instructions for all four in `rv.py`, with `0xED00`/`0xEBAC`/`0x828C` as
  boundaries, over 20,000 iterations. It asserts: `0x1069E` returns the `ptr[10] == 0xED00` match
  (randomizing both so the equal and unequal cases are hit); `0x106C0`/`0x106E0` tail-call
  `0xEBAC(code, 82, 0x2000BFBC)` exactly when `struct[8] >= 0` (else return), with `0x106E0` forcing
  `code = 82`; and `0x106E8` increments `[0x2000BFB4]` exactly when the `0x828C` gate returns 0. All pass.

Offline static analysis only; no hardware was accessed.
