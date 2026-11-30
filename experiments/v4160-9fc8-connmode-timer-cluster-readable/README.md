# 0x9FB2 / 0x9FC2 / 0x9FC8 / 0xA00C / 0xA024 — connection-mode timer/counter subsystem

Reconstruction of a coherent connection-mode timer/counter subsystem. A down-counter `gp[173]` is
reset to 25 and ticked; when it expires and the connection is in the right state, a 10-second timer
is armed (via the scheduler `0x9124`) whose callback is the conn-mode flag setter `0x9F7A`, which
drives `gp[172]`.

## Behavior

- **`0x9FB2()`** — if `gp[174] != 0`: clear `gp[174]` and tail-call `0x17320` (deferred-flag dispatch).
- **`0x9FC2()`** — return `gp[172]` (conn-mode flag getter).
- **`0x9FC8()`** — `gp[172] = 0`; `conn = *(void**)(gp+84)`; if `(conn[8] & 16)` **and**
  `status_8202() != 0` **and** `gp[354] == 0`, tail-call
  `scheduler_add_9124(&0x9F7A, 0, 10000, 0)` (arm a 10-second timer).
- **`0xA00C(v)`** — if `v > 24`: when `gp[173] == 0`, tail-call `0x9FC8()`; otherwise, when
  `v <= 24` and `gp[173] != 0`, decrement `gp[173]`.
- **`0xA024()`** — `gp[173] = 25`; tail-call `0x9F7A()` (reset counter + refresh flag).

## Verification

- `test.py` drives the real instructions in `rv.py` (31,000 total cases) with the tail targets
  (`0x17320`, `0x9124`, `0x9FC8`, `0x9F7A`) and the status call `0x8202` as boundaries:
  - `0x9FC2` (3,000), `0x9FB2` (5,000), `0x9FC8` (10,000, injecting `0x8202` status and randomizing
    `conn[8]`/`gp[354]` — asserting the exact scheduler args `(0x9F7A, 0, 10000, 0)` on arm and that
    `gp[172]` is always cleared), `0xA00C` (10,000), `0xA024` (3,000).
  - All assert the terminal (ret vs which tail), the register/memory effects, and the counter math
    against the model. All pass.

Offline static analysis only; no hardware was accessed.
