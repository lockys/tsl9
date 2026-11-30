# 0x92BA / 0x92F2 — device-identity helpers

Reconstruction of two functions over the chip factory-information page at `0x1FFFF7E8` / `0x1FFFF7EC`
(the same unique-id region that `0x18F56` reads).

## Behavior

- **`0x92BA(dst)`** — assemble a 14-byte device id:
  - `copy(dst, 0x1FFFF7EC, 8)` (first 8 bytes);
  - `copy(dst + 8, 0x1FFFF7E8, 6)` (next 6 bytes, tail call).
- **`0x92F2(ptr, len)`** — device-id match check: if `len != 14` return 1; otherwise build the local
  14-byte id and compare it to `ptr[0..13]`, returning 0 if identical, 1 otherwise.

## Verification

- `test.py` drives the real instructions in `rv.py` with the provider `+76` copy **performed in the
  harness** (so the assembled/compared buffers are actually filled):
  - `0x92BA` — 10,000 iterations; asserts the two copy calls `[(dst, 0x1FFFF7EC, 8), (dst+8,
    0x1FFFF7E8, 6)]` and that the resulting 14 bytes equal the factory-region bytes in that order.
  - `0x92F2` — 10,000 iterations; random `len` (biased to 14/13/15), and a `ptr` that either matches
    the built id or differs in one random byte; asserts the 0/1 result against the model.
  - All 20,000 pass.

Offline static analysis only; no hardware was accessed.
