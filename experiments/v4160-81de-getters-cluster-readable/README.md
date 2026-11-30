# 0x81DE / 0x81EE / 0x81F8 / 0x8202 — trivial getters

Reconstruction of four small read accessors (image offsets `0x081DE`, `0x081EE`, `0x081F8`,
`0x08202`). These are used as boundaries by the command/connection handlers (e.g. `0x81DE` in
`0xA2EE`, `0x8202` in the guard chain `0x1040E`).

## Behavior

| Fn | Behavior |
|----|----------|
| `0x81DE()` | `return ((*(gp+84))[5] & 3) + 1;` — a 2-bit field of the connection struct, mapped to `1..4` |
| `0x81EE()` | `return [0x2000BED5];` |
| `0x81F8()` | `return [0x2000BEEA];` |
| `0x8202()` | `return [0x2000BEE1];` |

## Verification

- `test.py` drives the real instructions for all four in `rv.py` (pure, no boundaries), over 20,000
  iterations with randomized `(*(gp+84))[5]` and the three global bytes. It asserts each return value
  against the model. All pass.

Offline static analysis only; no hardware was accessed.
