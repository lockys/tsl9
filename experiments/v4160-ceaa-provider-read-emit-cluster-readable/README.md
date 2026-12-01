# 0xCEAA / 0xCEC0 — provider read + field emit

Reconstruction of a provider-read tail wrapper and a field-to-event emitter.

## Behavior

- **`0xCEAA()`** — `tail provider[+72](0x2000BF24, 0, 20);`
  (read a 20-byte provider entry into RAM buffer `0x2000BF24`).
- **`0xCEC0(rec)`** — `tail 0xEBAC(((rec[4] >> 4) & 7) + 57, 57, 0x2000BF3C);`
  (map the 3-bit field `(rec[4]>>4)&7` to an event code in `[57..64]` and emit it).

`provider[+72]` is the read entry of the provider table at `0x40000` (invoked through a loaded
pointer); `0xEBAC` is the event-emit entry.

## Verification

- `test.py` drives the real instructions in `rv.py` (14,000 total cases):
  - `0xCEAA` (6,000) — seeds provider slot +72 with an even stub; asserts the read tail args
    `(0x2000BF24, 0, 20)`;
  - `0xCEC0` (8,000) — random `rec[4]`; asserts the `0xEBAC` tail args
    `(((rec[4]>>4)&7)+57, 57, 0x2000BF3C)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
