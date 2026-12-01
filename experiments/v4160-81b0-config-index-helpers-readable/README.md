# 0x81B0 / 0x81CA / 0x81DE / 0x820C / 0x821E / 0x828C — interval + config-slot helpers

Reconstruction of helpers around the connection-interval reading (provider slot +124) and the
gp+192 configuration-slot array (indices 0..2, status byte each at `gp+193+idx`).

## Behavior

- **`0x81B0()`** — `return (provider[+124]() * 10) >> 4;` (raw ticks → units).
- **`0x81CA()`** — `return 0x81B0() * 1000;`
- **`0x81DE()`** — `return (conn[5] & 3) + 1;` (1..4).
- **`0x820C(idx)`** — `if (idx <= 2) [gp+193+idx] = 0;` (clear a config slot).
- **`0x821E(idx)`** — `if (conn[4] & 8) return 0; if (idx > 2) return 0; return ([gp+193+idx] < 3);`
- **`0x828C()`** — `return ([0x2000BFB4] >= 4);`

## Verification

- `test.py` drives the real instructions in `rv.py` (42,000 total cases):
  - `0x81B0`/`0x81CA` (8,000 each) — provider slot +124 stub with injected ticks; assert
    `(V*10)>>4` and `((V*10)>>4)*1000`;
  - `0x81DE` (6,000) — random `conn[5]`; assert `(conn[5]&3)+1`;
  - `0x820C` (6,000) — random idx 0..7; assert the slot is cleared iff `idx<=2`;
  - `0x821E` (10,000) — random idx/`conn[4]`/slot; assert the gated `<3` predicate;
  - `0x828C` (4,000) — assert `[0x2000BFB4] >= 4`.
  - All pass.

Offline static analysis only; no hardware was accessed.
