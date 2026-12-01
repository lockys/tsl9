# 0xAB7C / 0xABC4 / 0xABF2 / 0xABFC — connection-state transition + caller + getters

Reconstruction of a connection-state transition handler, its gated caller driven by a link
field, and two leaf status getters.

## Behavior

- **`0xAB7C(new_state)`**
  ```
  cur = [0x2000BEE8];
  if (cur == new_state) return 0;                 // unchanged
  if (query_8202())
      dispatch_167a6(new_state < cur ? 150 : 151);// 150 = down-transition, 151 = up
  [0x2000BEE8] = new_state;
  return 1;
  ```
- **`0xABC4(link)`**
  ```
  if ([0x2000BEE0] != 0) return;                  // gated off
  ns = (((link[4] & 31) - 1) & 0xFF);
  if (ab7c(ns)) tail 0x13C4E();
  ```
- **`0xABF2()`** — `return (uint8)[0x2000BEE0];` (the 0xABC4 gate byte).
- **`0xABFC()`** — `return ([0x2000C268] >> 8) & 1;` (bit 8 of a status halfword).

`0x8202` state-query predicate, `0x167A6` event dispatch, `0x13C4E` follow-up handler.
The state byte `0x2000BEE8` is the same one returned by `0xAB68`.

## Verification

- `test.py` drives the real instructions in `rv.py` (48,000 total cases) with boundary
  injection at `0x8202` (query) and `0x167A6` (dispatch), terminal `0x13C4E`/DONE:
  - `0xAB7C` (20,000) — random `cur`/`new`/query; asserts the unchanged early-return, the
    direction-dependent event code (150 vs 151), the stored state, and the return value;
  - `0xABC4` (20,000) — random gate/link byte/`cur`/query; drives the full inlined call into
    `0xAB7C`; asserts the gate, the `ns` derivation, the dispatch, and the `0x13C4E` tail
    only when the transition applied;
  - `0xABF2` (3,000) and `0xABFC` (5,000) — assert the returned byte / extracted bit.
  - All pass.

Offline static analysis only; no hardware was accessed.
