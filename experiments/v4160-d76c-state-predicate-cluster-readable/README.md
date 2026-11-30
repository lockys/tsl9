# 0xD76C / 0xD7A4 / 0xD7B0 / 0xD7BC / 0xD7C8 — state predicate + enter-setters

Reconstruction of a 4-byte "all equal 2" readiness predicate and four state-enter setters that write
the state byte at `0x2000BF6E`.

## Behavior

- **`0xD76C()`** — return `([0x2000BF6A]==2 && [0x2000BF6C]==2 && [0x2000BF6B]==2 && [0x2000BF6D]==2)
  ? 1 : 0`.
- **`0xD7A4()`** — `[0x2000BF6E] = 20`.
- **`0xD7B0()`** — `[0x2000BF6E] = 21`.
- **`0xD7BC()`** — `[0x2000BF6E] = 22`.
- **`0xD7C8()`** — `[0x2000BF6E] = 23`.

## Verification

- `test.py` drives the real instructions in `rv.py` (50,000 total cases):
  - `0xD76C` (30,000) — the four source bytes randomized (biased to 2); asserts the 1/0 result.
  - the four setters (5,000 iterations ×4) — assert `[0x2000BF6E]` takes the constant.
  - All pass.

Offline static analysis only; no hardware was accessed.
