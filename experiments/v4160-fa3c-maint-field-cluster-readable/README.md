# 0xFA3C / 0xFA4A / 0xFA50 / 0xFA62 — maintenance field helpers

Reconstruction of four helpers around the `gp[276..]` connection-field block (used by the periodic
maintenance task `0xE0BA`).

## Behavior

- **`0xFA3C()`** — `gp[277] = gp[276]` (snapshot current → previous, one byte).
- **`0xFA4A()`** — `(uint16)gp[278] = 0`.
- **`0xFA50()`** — tail `provider+72(&gp[276], 0, 5)` (zero the 5-byte field block).
- **`0xFA62(conn)`** — `f = (conn[4] >> 1) & 7`; if `gp[281] != f` then `gp[281] = f` and tail
  `sub_fd6a(0)`; else return.

## Verification

- `test.py` drives the real instructions in `rv.py` (35,000 total cases):
  - `0xFA3C` (5,000) — asserts `gp[277]` takes `gp[276]`;
  - `0xFA4A` (5,000) — asserts the `gp[278]` halfword is cleared;
  - `0xFA50` (5,000) — `provider+72` as a stop; asserts the tail args `(gp+276, 0, 5)`;
  - `0xFA62` (20,000) — `0xFD6A` as a stop; for random `conn[4]` and `gp[281]`, asserts the change
    is detected, `gp[281]` updated, and `sub_fd6a(0)` tail-called only on change.
  - All pass.

Offline static analysis only; no hardware was accessed.
