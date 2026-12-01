# 0x9AE4 / 0x9AF0 / 0x9B02 / 0x9B36 — GPIOA PA1 output-drive cluster

Reconstruction of four functions that drive GPIO PA1 on the STM32F1-style GPIOA block at
`0x40010800` (ODR +0x0C, BSRR +0x10, BRR +0x14), gated by the software latch flag `[gp+168]`.

## Behavior

- **`0x9AE4()`** — `BRR = 2;` (clear PA1).
- **`0x9AF0()`** — `if ([gp+168] == 0) BSRR = 2;` (set PA1 when not latched).
- **`0x9B02(on)`** — `sched_cancel_90b0(&0x9AD2); [gp+168] = on;`
  then `on ? BRR = 2 : 0x9AF0()` (latched → clear PA1; released → set PA1).
- **`0x9B36()`** — `if ([gp+168] == 0) ODR ^= 2;` (toggle PA1 when not latched).

`0x9AD2` is the toggle-timer callback cancelled by `0x9B02`.

## Verification

- `test.py` drives the real instructions in `rv.py` (18,000 total cases):
  - `0x9AE4` (2,000) — asserts the 32-bit `BRR` write of 2;
  - `0x9AF0` (4,000) — random flag; asserts `BSRR == 2` iff `[gp+168]==0`;
  - `0x9B36` (4,000) — random flag + ODR seed; asserts `ODR ^= 2` iff `[gp+168]==0`;
  - `0x9B02` (8,000) — random `on`; `0x90B0` as boundary; asserts `cancel(&0x9AD2)`,
    `[gp+168]==on`, and `BRR==2` (on != 0) or the `0x9AF0` tail producing `BSRR==2` (on == 0).
  - All pass.

Offline static analysis only; no hardware was accessed.
