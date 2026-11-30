# 0xBD0A / 0xBD3A / 0xBD46 / 0xBD50 / 0xBD5A / 0xBD64 — command-state accessors + conditional issue

Reconstruction of five accessors for the command-state globals around `0x2000BF0C`–`0x2000BF13`,
plus the conditional command-issue helper `0xBD0A` (which latches command `15` at `0x2000BF0C`, the
same latch written by `0xB6EA`).

## Behavior

- **`0xBD3A()`** — `[0x2000BF0D] = 12`.
- **`0xBD46()`** — return `&[0x2000BF11]`.
- **`0xBD50()`** — return `&[0x2000BF10]`.
- **`0xBD5A(v)`** — `[0x2000BF13] = (uint8)v`.
- **`0xBD64()`** — return `(uint8)[0x2000BF13]`.
- **`0xBD0A(v)`** — if `[0x2000BEFD] == v` return; `r = sub_d052()`; if `r == 2` return;
  `sub_171de(r)`; `[0x2000BF0C] = 15`.

## Verification

- `test.py` drives the real instructions in `rv.py` (45,000 total cases):
  - the five accessors (5,000 iterations ×5 checks) — assert the set/get/address of each global;
  - `0xBD0A` (20,000) — `0xD052` (injected `r`) and `0x171DE` as boundaries; `[0x2000BEFD]` biased to
    equal/differ from `v`, `r` biased to `2`. Asserts the exact call sequence and the `[0x2000BF0C]`
    latch write only on the issue path. All pass.

Offline static analysis only; no hardware was accessed.
