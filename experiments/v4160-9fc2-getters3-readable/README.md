# 0x9FC2 / 0xABF2 / 0xABFC — trivial getters

Reconstruction of three small read accessors (image offsets `0x09FC2`, `0x0ABF2`, `0x0ABFC`). Used as
boundaries by the connection/interval handlers (e.g. `0x9FC2` and `0xABF2` in `0x171DE`).

## Behavior

| Fn | Behavior |
|----|----------|
| `0x9FC2()` | `return gp[172];` |
| `0xABF2()` | `return [0x2000BEE0];` |
| `0xABFC()` | `return ([0x2000C268].halfword >> 8) & 1;` — bit 8 of a 16-bit status word |

## Verification

- `test.py` drives the real instructions for all three in `rv.py` (pure, no boundaries), over 20,000
  iterations with randomized `gp[172]`, the `0x2000BEE0` byte, and the `0x2000C268` halfword. It asserts
  each return value against the model (the global addresses were confirmed by scanning). All pass.

Offline static analysis only; no hardware was accessed.
