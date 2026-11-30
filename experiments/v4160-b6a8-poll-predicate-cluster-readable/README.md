# 0xB6A8 / 0xB6BC — poll predicate + self-rescheduling poll

Reconstruction of a 2-bit-field predicate and the self-rescheduling 100-unit poll built on it.

## Behavior

- **`0xB6A8()`** — return `((uint8)[0x2000C234] & 0x30) == 0x20 ? 1 : 0` (the 2-bit field at bits
  4–5 equals `0b10`).
- **`0xB6BC()`** — `r = 0xB6A8()`; `[0x2000BF01] = r`; if `r != 0`, tail-call
  `scheduler_add_9124(&0xB6BC, 0, 100, 0)` (re-poll itself every 100 units while the predicate holds);
  otherwise return.

## Verification

- `test.py` drives the real instructions in `rv.py` **exhaustively over all 256 byte values** (512
  checks):
  - `0xB6A8` — asserts the predicate for every `[0x2000C234]` value.
  - `0xB6BC` — `0xB6A8` runs natively over the seeded byte; `0x9124` is a terminal stop. Asserts the
    `[0x2000BF01]` latch equals the predicate, and that it self-reschedules `(0xB6BC, 0, 100, 0)` iff
    the predicate is true (else returns). All pass.

Offline static analysis only; no hardware was accessed.
