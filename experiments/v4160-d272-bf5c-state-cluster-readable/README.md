# 0xD272 / 0xD2EE / 0xD314 / 0xD322 / 0xD3C6 / 0xD3E8 — 0x2000BF5C state block

Reconstruction of a small state block around `0x2000BF5C`: a halfword flag at `0x2000BF5C`
(low byte written by `0xD2EE`) with two boolean projections, byte flags at `0x2000BF5E`/`0x2000BF5F`,
and a provider read.

## Behavior

- **`0xD272()`** — `tail provider[+72](0x2000BF48, 0, 19);`
- **`0xD2EE(on)`** — `*(u8*)0x2000BF5C = on; select_9792(*(u16*)0x2000BF5C != 0); tail 0x13D48(0);`
- **`0xD314()`** — `return (*(u16*)0x2000BF5C != 0);`
- **`0xD322()`** — `return (*(u16*)0x2000BF5C != 0) << 1;`
- **`0xD3C6(on)`** — `select_9792(on); *(u8*)0x2000BF5E = (on == 0) ? 2 : 1;`
- **`0xD3E8()`** — `return (*(u8*)0x2000BF5F != 0);`

`provider[+72]` provider-table read, `0x9792` profile-select, `0x13D48` deferred work.

## Verification

- `test.py` drives the real instructions in `rv.py` (37,000 total cases):
  - `0xD272` (3,000) — provider slot +72 stub; asserts read tail args `(0x2000BF48, 0, 19)`;
  - `0xD2EE` (10,000) — random `on` + high byte; asserts the low-byte write, the
    `select_9792(hw!=0)` call, and the `0x13D48(0)` tail;
  - `0xD314`/`0xD322` (6,000 each) — random halfword; assert the boolean / shifted boolean;
  - `0xD3C6` (8,000) — asserts `select_9792(on)` then `[0x2000BF5E] = on==0 ? 2 : 1`;
  - `0xD3E8` (4,000) — asserts `[0x2000BF5F] != 0`.
  - All pass.

Offline static analysis only; no hardware was accessed.
