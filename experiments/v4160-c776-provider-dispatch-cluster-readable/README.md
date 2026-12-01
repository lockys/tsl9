# 0xC776 / 0xC798 / 0xC462 — provider-table dispatch + getter

Reconstruction of two provider-table dispatch wrappers and a leaf equality getter.

## Behavior

- **`0xC776(value)`** — `provider[+76](gp+220, value, 7); tail 0xC6A8((void*)0x2000C290);`
  (write the gp+220 handle entry, then the post-write continuation).
- **`0xC798()`** — `tail provider[+72](gp+220, 0, 7);` (read the gp+220 handle entry).
- **`0xC462()`** — `return ([0x2000BF18] == 1);`

The provider function table lives at `0x40000`; slot `+72` is the read entry and `+76` the
write entry, both invoked through a loaded function pointer (`jalr`/`jr`). `gp+220` is
`0x200040DC`.

## Verification

- `test.py` drives the real instructions in `rv.py` (20,000 total cases):
  - `0xC776` (8,000) — seeds slot +76 with an even stub; asserts the write call args
    `(gp+220, value, 7)`, then the `0xC6A8(0x2000C290)` tail;
  - `0xC798` (8,000) — seeds slot +72; asserts the read tail args `(gp+220, 0, 7)`;
  - `0xC462` (4,000) — asserts `[0x2000BF18] == 1`.
  - All pass.

Offline static analysis only; no hardware was accessed.
