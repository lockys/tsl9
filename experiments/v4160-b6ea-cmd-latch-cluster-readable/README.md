# 0xB6EA / 0xB6F4 — command-latch helpers

Reconstruction of two command helpers. The current command byte is latched at `0x2000BF0C`.
`0xB6EA` is the dispatch target of `0xA204` (which calls it with command codes 1/3/9/10/11/12).

## Behavior

- **`0xB6EA(cmd)`** — `[0x2000BF0C] = (uint8)cmd` (latch only).
- **`0xB6F4(cmd)`** — command processor: if `(uint8)(cmd - 1) > 17` (outside the valid 1..18 range)
  return; otherwise `sub_171de(cmd)`; if `cmd <= 11 || cmd == 18` call `0x9FC8()` (arm the conn-mode
  timer); then `[0x2000BF0C] = (uint8)cmd`.

## Verification

- `test.py` drives the real instructions in `rv.py` (25,000 total cases):
  - `0xB6EA` (5,000) — random command; asserts the latched byte.
  - `0xB6F4` (20,000) — commands biased to the 1/11/12/17/18/19 boundaries; `0x171DE` and `0x9FC8`
    as boundaries. Asserts: no calls / no latch when out of range; otherwise the exact call sequence
    (`171de(cmd)` then `9fc8()` iff `cmd<=11||cmd==18`) and the latched byte.
  - All pass.

Offline static analysis only; no hardware was accessed.
