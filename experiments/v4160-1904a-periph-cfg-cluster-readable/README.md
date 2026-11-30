# 0x1904A / 0x19076 / 0x1908C — peripheral-config cluster

Three small STM32-style register helpers at image offsets `0x1904A`, `0x19076`, `0x1908C`
(immediately after `GPIO_Init` at `0x18F88`).

## Behavior

- **`0x1904A(port, line)`** — AFIO EXTI line source select (`GPIO_EXTILineConfig`). The EXTICR
  array lives at AFIO base `0x40010000` + `8`; register `EXTICR[line >> 2]` (addr
  `0x40010000 + (line & 0xFC) + 8`) has its 4-bit field at `(line & 3) * 4` cleared and set to
  `port`.
- **`0x19076(enable)`** — PWR backup-domain write access (`PWR_BackupAccessCmd`). `[0x40007000]`
  (PWR_CR) bit 8 (DBP) is set when `enable != 0`, cleared otherwise.
- **`0x1908C(value)`** — RCC CFGR `[15:14]` field update. `[0x40021004]` (RCC_CFGR) bits 14..15 are
  cleared, then OR'd with `value`.

## Verification

- `test.py` drives the real instructions for all three in `rv.py` over 20,000 iterations against
  independent Python models. For `0x1904A` it randomizes `port` (0..15) and `line` (realistic 0..15
  plus 0..255 fuzz) and the prior register; for `0x19076` it randomizes `enable` (0 and non-zero)
  and PWR_CR; for `0x1908C` it randomizes the value and RCC_CFGR. All three register outcomes match
  their models exactly. All pass.

Offline static analysis only; no hardware was accessed.
