# 0x10556 / 0x1056E / 0x1059C / 0x105C4 — magnitude + frame-descriptor predicates

Reconstruction of four leaf helpers (image offsets `0x10556`, `0x1056E`, `0x1059C`, `0x105C4`).

## Behavior

- **`0x10556()`** — return `abs((int16) gp[320])` as a 16-bit value. Implemented branchlessly as
  `(x ^ (x >> 31)) - (x >> 31)` then truncated to 16 bits (the `gp[320]` signal level produced by
  `0x10440`).
- **`0x1056E(ptr)`** — return 1 iff `ptr[3] ∈ {9, 10}` **and** halfwords `ptr[4]` and `ptr[6]` are 0
  **and** `ptr[8] == 0`.
- **`0x1059C(ptr)`** — return 1 iff `ptr[3] == 0` **and** halfwords `ptr[4]`, `ptr[6]`, `ptr[8]` are 0
  **and** `ptr[10] == 0`.
- **`0x105C4(ptr)`** — return 1 iff `ptr[3] == 4`.

The two multi-field predicates answer "is this frame descriptor empty / in its default state?" for two
descriptor layouts (one keyed on type 9/10, one on type 0); `0x105C4` is a simple type-equals-4 test.

## Verification

- `test.py` drives the real instructions for all four in `rv.py` (pure leaves, no boundaries), over
  20,000 iterations. For `0x10556` it randomizes `gp[320]` across the full 16-bit range and checks the
  absolute value; for the three predicates it randomizes the descriptor bytes and checks the returned
  boolean against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
