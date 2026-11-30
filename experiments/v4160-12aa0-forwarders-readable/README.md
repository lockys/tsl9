# 0x12AA0 / 0x12ABE — conditional forwarders

Reconstruction of two conditional forwarders (image offsets `0x12AA0..0x12AB8`, `0x12ABE..0x12ACC`).

## Behavior

- **`0x12AA0(arg)`** — run the subsystem init `0x1070A()`, then forward by argument:
  `if (arg == 0) tail 0x129C4(0); else tail 0x16DAC(arg);`
- **`0x12ABE(a0, a1, a2)`** — `if (a0 == 0) tail 0x128FE(a1, a2); else tail 0x16CC4(a0, a1, a2, 0);`
  (the `a0 == 0` branch drops `a0` and shifts `a1`/`a2` down; the other branch forwards all three plus
  a zero fourth argument).

## Verification

- `test.py` drives the real instructions for both in `rv.py`, with `0x1070A`/`0x129C4`/`0x16DAC`/
  `0x128FE`/`0x16CC4` as boundaries, over 20,000 iterations. For `0x12AA0` it asserts the `0x1070A()`
  call followed by the correct argument-conditioned tail (`0x129C4(0)` vs `0x16DAC(arg)`). For
  `0x12ABE` it asserts the correct tail and argument reshaping for both branches. All pass.

Offline static analysis only; no hardware was accessed.
