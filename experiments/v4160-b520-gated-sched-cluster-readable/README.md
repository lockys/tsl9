# 0xB520 / 0xB572 / 0xB584 — gated scheduler + state pair

Reconstruction of a gated 3-second scheduler and a small state setter/getter pair.

## Behavior

- **`0xB520()`** — gated scheduler: if `(conn[96] & 0xC0) == 0` return; if `(uint8)(gp[357] - 1) > 3`
  return; if `sub_f65c() != 0` return; if `sub_d3e8() != 0` return; else tail
  `scheduler_add_9124(&0xB29A, 0, 3000, 0)`.
- **`0xB572(flag)`** — `[0x2000BEED] = flag ? 1 : 2`; tail `sub_9792()`.
- **`0xB584()`** — return `[0x2000BEED] == 1 ? 1 : 0`.

## Verification

- `test.py` drives the real instructions in `rv.py` (40,000 total cases):
  - `0xB520` (30,000) — `0xF65C`/`0xD3E8` (injected) and `0x9124` as boundaries; fuzzing `conn[96]`,
    `gp[357]`, and the two gate returns. Asserts the exact terminal (ret at each gate vs the final
    `sched(0xB29A, 0, 3000, 0)`) and the ordered gate-call list.
  - `0xB572` (5,000) — `0x9792` as a tail stop; asserts `[0x2000BEED]` is `1` (flag set) or `2`.
  - `0xB584` (5,000) — asserts the `== 1` predicate.
  - All pass.

Offline static analysis only; no hardware was accessed.
