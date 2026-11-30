# 0x18F88 — GPIO port initializer (STM32-style GPIO_Init)

Reconstruction of the original v4.1.60 function at image offset `0x18F88..0x19048`. It is the
canonical STM32-style `GPIO_Init`: for each selected pin it programs the 4-bit mode/config nibble
into the port's `CRL` (pins 0..7) or `CRH` (pins 8..15) configuration register, and for the two
input-with-bias modes it seeds the pin's initial level through `BRR`/`BSRR`.

## Signature

- `a0` = GPIO port register bank: `CRL=+0`, `CRH=+4`, `IDR=+8`, `ODR=+12`, `BSRR=+16 (0x10)`, `BRR=+20 (0x14)`.
- `a1` = init descriptor: `pin_mask=+0` (uint16), `speed=+4`, `mode=+8`.

## Behavior

- `currentmode = mode & 0x0F`; if `mode & 0x10` (output), `currentmode |= speed`.
- Pins 0..7 (if `mask & 0xFF`): for each selected `pos`, clear and set the nibble at `pos*4` in a
  working copy of `CRL`, then write `CRL` back once.
- Pins 8..15 (if `mask > 0xFF`): same into `CRH`, nibble at `pos*4 - 32`.
- Per selected pin: `mode == 0x28` (40, input pull-down) → `BRR = pinpos` (drive low);
  `mode == 0x48` (72, input pull-up) → `BSRR = pinpos` (drive high).

## Verification

- `test.py` drives the real instructions from `0x18F88` in `rv.py` over 20,000 iterations against an
  independent Python model, randomizing the 16-bit pin mask, speed, mode (60% drawn from the
  canonical STM32 mode set `{0x00,0x04,0x08,0x0C,0x10,0x14,0x18,0x1C,0x28,0x48}`, 40% full fuzz), and
  the prior `CRL`/`CRH`/`BSRR`/`BRR` contents. It asserts all four registers match the model
  exactly (including the `BRR`/`BSRR` last-write-wins semantics). All pass.

Offline static analysis only; no hardware was accessed.
