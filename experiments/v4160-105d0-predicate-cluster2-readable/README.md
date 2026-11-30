# 0x105D0 / 0x105EC / 0x1061C — descriptor predicates + self-rearm clearer

Reconstruction of three leaf helpers (image offsets `0x105D0`, `0x105EC`, `0x1061C`).

## Behavior

- **`0x105D0(ptr)`** — return 1 iff `ptr[7] == 0` **and** the halfword `ptr[8]` is 0 **and**
  `ptr[10] == 0` (an "empty descriptor?" test for a third frame layout, companion to `0x1056E` /
  `0x1059C` in `v4160-10556-*`).
- **`0x105EC(ptr)`** — a field-type validator: if `ptr[4] > 14` return 0; otherwise return 1 iff
  `(ptr[5] & 0xDF) == 16` (i.e. `ptr[5] ∈ {0x10, 0x30}`) **or** `ptr[5] == 32` **or** `ptr[5] == 244`.
- **`0x1061C()`** — clear the flag byte `[0x2000BFB8]`, then tail-call `0x90B0(&0x1061C)` to re-arm
  itself (self pointer `auipc 0x10624 − 8 = 0x1061C`).

## Verification

- `test.py` drives the real instructions in `rv.py`. The two predicates (pure leaves) run over 20,000
  iterations with randomized descriptor bytes, asserting the returned boolean against an independent
  model. `0x1061C` runs with `0x90B0` as a boundary, asserting the `[0x2000BFB8]` byte is cleared and
  the tail call `0x90B0(0x1061C)` occurs with the correct self pointer. All pass.

Offline static analysis only; no hardware was accessed.
