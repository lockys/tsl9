# 0x81AA / 0x81B0 / 0x81CA / 0x81EE / 0x81F8 — accessor & converter cluster

Reconstruction of five small accessors / converters.

## Behavior

- **`0x81AA()`** — return `(uint8)gp[167]`.
- **`0x81B0()`** — `v = provider+124();` return `(v * 10) >> 4` (a scaled reading, ×10/16).
- **`0x81CA()`** — return `0x81B0() * 1000` (same reading scaled to a larger unit).
- **`0x81EE()`** — return `(uint8)[0x2000BED5]`.
- **`0x81F8()`** — return `(uint8)[0x2000BEEA]`.

## Verification

- `test.py` drives the real instructions in `rv.py` over 5,000 iterations (25,000 total checks):
  - the three getters each assert the returned byte equals the seeded global;
  - `0x81B0` / `0x81CA` use **boundary injection** on `provider+124` (returning a random `v` spanning
    8/16/20-bit magnitudes) and assert `(v*10)>>4` and `((v*10)>>4)*1000` respectively.
  - All pass.

Offline static analysis only; no hardware was accessed.
