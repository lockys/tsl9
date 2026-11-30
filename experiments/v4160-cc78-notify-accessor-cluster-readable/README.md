# 0xCC78 / 0xCC82 / 0xCC8C — notification-stream state + stop handler

Reconstruction of a notification-stream state byte at `0x2000BF25` (setter/getter) and the stream
stop/notify handler. `0xCC82`/`0xCC78` are the query/set used by `0xEDA6`; `0xCC8C` is a follow-up in
the periodic task `0xE0BA`.

## Behavior

- **`0xCC78(v)`** — `[0x2000BF25] = v`.
- **`0xCC82()`** — return `(uint8)[0x2000BF25]`.
- **`0xCC8C(a0, a1)`** — `[0x2000BF29] = 0`; `sub_c7aa()`; if `a0 == 0` → `[0x2000BF25] = 0`;
  if `a1 != 0` → `sub_9792(a0)`; tail `deferred_13d48(0)`.

## Verification

- `test.py` drives the real instructions in `rv.py` (30,000 total cases):
  - `0xCC78`/`0xCC82` (5,000 iterations ×2) — assert the set/get of `[0x2000BF25]`.
  - `0xCC8C` (20,000) — `0xC7AA`, `0x9792`, `0x13D48` as boundaries; for random `a0`/`a1` it asserts
    the ordered events (`c7aa`, optional `9792(a0)`, tail `13d48(0)`), that `[0x2000BF29]` is cleared,
    and `[0x2000BF25]` cleared iff `a0 == 0`.
  - All pass.

Offline static analysis only; no hardware was accessed.
