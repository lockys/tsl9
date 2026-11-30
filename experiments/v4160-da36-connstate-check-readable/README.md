# 0xDA36 — connection-state checker

Reconstruction of the original v4.1.60 function at image offset `0xDA36..0xDA72`. A connection-state
checker gated on `conn[6]`: it only acts when bit 7 is set; it forwards to `0xFE1C(1)` when called
with a non-zero argument, otherwise checks bit 4 (and a sub-condition `0xD76C`) to decide whether to
forward `0xFE1C(0)` or just return. `conn = *(uint8_t**)(gp+84)`.

## Behavior

`0xDA36(a0)`:

- `c = conn[6]`; if `(c & 0x80) == 0` return;
- if `a0 != 0` tail `sub_fe1c(1)`;
- else if `(c & 0x10) == 0` tail `sub_fe1c(0)`;
- else if `sub_d76c() == 0` return;
- else tail `sub_fe1c(0)`.

## Verification

- `test.py` drives the real instructions from `0xDA36` in `rv.py` over 40,000 iterations with
  `0xD76C` (injected) and `0xFE1C` as boundaries. For random `a0`, `conn[6]`, and the sub-condition
  return, it asserts the terminal (ret / `fe1c(0|1)`) and whether `0xD76C` was consulted against the
  model. All pass.

Offline static analysis only; no hardware was accessed.
