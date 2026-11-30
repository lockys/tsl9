# 0xEF6C / 0xF016 — sequence getter + parameterized pump start

Reconstruction of a sequence-bit getter and a parameterized pump-start variant.

## Behavior

- **`0xEF6C()`** — return `(uint8)[0x2000BF8C]` (the pulse sequence bit).
- **`0xF016(p0, p1)`** — start the `0xEEE0` pulse variant with two stashed parameters:
  - `[0x2000BF8D] = p1`;
  - `stop_ee9a()` (stop any running pump);
  - `[0x2000BF8E] = p0`;
  - `*active2_ptr_bd46() = 1` (mark active, `[0x2000BF11] = 1`);
  - tail `scheduler_add_9124(&0xEEE0, 0, 20, 0)`.

## Verification

- `test.py` drives the real instructions in `rv.py` (25,000 total cases):
  - `0xEF6C` (5,000) — asserts the returned byte equals the seeded `[0x2000BF8C]`.
  - `0xF016` (20,000) — `0xEE9A` and `0x9124` as boundaries (`0xBD46` native). For random `p0`/`p1`,
    asserts the `stop` call, the two stashed params at `0x2000BF8D`/`0x2000BF8E`, the active byte
    `[0x2000BF11] == 1`, and the exact tail schedule `(0xEEE0, 0, 20, 0)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
