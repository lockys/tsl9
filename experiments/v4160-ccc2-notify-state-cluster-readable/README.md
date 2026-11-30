# 0xCCC2 / 0xCCF6 / 0xCD44 / 0xCD4E / 0xCD58 — connection notify-state helpers

Reconstruction of five connection notification-state helpers around `0x2000BF24..0x2000BF2C`.
`conn = *(uint8_t**)(gp+84)`.

## Behavior

- **`0xCCC2()`** — if `[0x2000BF26] != 0`: `stream_stop_cc8c(0, 0)`; tail `field_adapter_f688(0, 0)`;
  else if `[0x2000BF25] != 0`: `[0x2000BF25] = 0`.
- **`0xCCF6()`** — if `status_8202() == 0`: tail `0xCCC2()`; else if
  `(conn[7] & 0x30) == 0x10 && (uint8)(gp[357]-1) <= 3`: `[0x2000BF25] ^= 1`.
- **`0xCD44()`** — return `(uint8)[0x2000BF26]`.
- **`0xCD4E()`** — return `(uint8)[0x2000BF27]`.
- **`0xCD58(a0, a1)`** — `[0x2000BF2B] = a0`; `[0x2000BF2C] = a1`.

## Verification

- `test.py` drives the real instructions in `rv.py` (45,000 total cases):
  - `0xCCC2` (15,000) — `0xCC8C`/`0xF688` as boundaries; asserts the branch (`cc8c(0,0)`+tail
    `f688(0,0)` vs clearing `[0x2000BF25]` vs no-op).
  - `0xCCF6` (15,000) — `0x8202`/`0xCCC2` as boundaries; asserts the tail to `0xCCC2` when the status
    is 0, and the `[0x2000BF25]` toggle only when the connection/config gate holds.
  - getters/setter (5,000 iterations ×3) — assert the reads/writes.
  - All pass.

Offline static analysis only; no hardware was accessed.
