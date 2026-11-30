# 0xA02E / 0xA04A — self-rearming 5-second timer

Reconstruction of a self-rearming 5-second timer built on the deferred-flag dispatch `0x9FB2` and the
scheduler `0x9124`.

## Behavior

- **`0xA02E()`** — `gp[174] = 1`; tail-call `scheduler_add_9124(&0x9FB2, 0, 5000, 0)` (arm a 5-second
  timer whose callback is `0x9FB2`).
- **`0xA04A()`** — if `gp[174] != 0`, tail-call `0xA02E()` (keep re-arming while the flag is set);
  otherwise return.

## Verification

- `test.py` drives the real instructions in `rv.py` over 20,000 iterations:
  - `0xA02E` (10,000) — the scheduler `0x9124` is a stop; asserts the exact args
    `(0x9FB2, 0, 5000, 0)` and that `gp[174]` is set to 1.
  - `0xA04A` (10,000) — `0xA02E` is a stop; asserts it tail-calls `0xA02E` iff `gp[174] != 0`, else
    returns.
  - All pass.

Offline static analysis only; no hardware was accessed.
