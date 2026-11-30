# 0xF746 / 0xF78C / 0xF7D2 — characteristic-field checker getters

Reconstruction of three more members of the `0xF6xx`/`0xF7xx` characteristic-field checker family.
Each returns one field-state byte from the `0x2000BF9B..0x2000BFA4` block that the periodic task
`0xE0BA` polls.

## Behavior

- **`0xF746()`** — return `(uint8)[0x2000BFA4]`.
- **`0xF78C()`** — return `(uint8)[0x2000BF9C]`.
- **`0xF7D2()`** — return `(uint8)[0x2000BF9B]`.

## Verification

- `test.py` drives the real instructions in `rv.py` over 10,000 iterations ×3 (30,000 checks),
  asserting each returns the seeded state byte. All pass.

Offline static analysis only; no hardware was accessed.
