# 0x19106 / 0x19124 — RCC peripheral-clock-enable helpers

Reconstruction of two STM32-style RCC clock gates at image offsets `0x19106` and `0x19124`, in the
`0x40021000` (RCC) block. Together with the already-reconstructed `0x19142` (APB1ENR at `+0x1C`,
see `v4160-19142-cond-bitfield-cluster-readable`) they form the `RCC_*PeriphClockCmd` family.

Each takes `(mask, enable)`:

- `enable != 0` → `reg |= mask`
- `enable == 0` → `reg &= ~mask`

| Fn | Register | Name |
|----|----------|------|
| `0x19106` | `0x40021014` | `RCC_AHBENR` (AHB bus clock enable) |
| `0x19124` | `0x40021018` | `RCC_APB2ENR` (APB2 bus clock enable) |

## Verification

- `test.py` drives the real instructions for both in `rv.py` over 20,000 iterations (10,000 each),
  randomizing `mask`, `enable` (0 and non-zero), and the prior register value. It asserts the
  register equals `(old | mask)` when enabling and `(old & ~mask)` when disabling. All pass.

Offline static analysis only; no hardware was accessed.
