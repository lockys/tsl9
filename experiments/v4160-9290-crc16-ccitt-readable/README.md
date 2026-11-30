# 0x9290 — CRC-16/CCITT (XMODEM) byte update

Reconstruction of the original v4.1.60 function at image offset `0x9290..0x92B8`. It is the standard
CRC-16/CCITT (XMODEM) per-byte update: polynomial `0x1021`, MSB-first, no input/output reflection,
processed on a running 16-bit CRC.

## Behavior

`0x9290(crc, byte)`:

- `crc ^= (byte << 8)`;
- repeat 8 times: `crc = (crc & 0x8000) ? ((crc << 1) ^ 0x1021) : (crc << 1)` (kept 16-bit);
- return `crc`.

## Verification

- `test.py` drives the real instructions from `0x9290` in `rv.py` for **16,384 cases**: all 256 byte
  values against 64 CRC states (including `0x0000`, `0xFFFF`, and random states), each compared to an
  independent CRC-16/CCITT model.
- It also confirms the canonical XMODEM check vector: CRC of `"123456789"` starting from `0x0000`
  equals `0x31C3`.
- All pass.

Offline static analysis only; no hardware was accessed.
