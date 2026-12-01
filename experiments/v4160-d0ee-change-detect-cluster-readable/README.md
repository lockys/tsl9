# 0xD0EE / 0xD104 / 0xD14A / 0xD190 / 0xD196 / 0xD1A8 — snapshot change-detect cluster

Reconstruction of a 4-byte "last seen" snapshot block at `[gp+232..235]` with two change
detectors (reading different record offsets), two provider-table reads that refill it, and two
pointer getters.

## Behavior

- **`0xD0EE()`** — `tail provider[+72](0x2000BF38, 0, 16);`
- **`0xD104(rec)`** — if `[gp+232..235] != {rec[3],rec[4],rec[5],rec[6]}`: update + `tail 0x13C4E`;
  else return.
- **`0xD14A(rec)`** — if `[gp+232..235] != {rec[3],rec[5],rec[7],rec[9]}`: update + `tail 0x13C4E`;
  else return.
- **`0xD190()`** — `return &[gp+232];`
- **`0xD196()`** — `tail provider[+72](&[gp+232], 0, 4);`
- **`0xD1A8()`** — `return (void*)0x2000BF48;`

`provider[+72]` is the provider-table read entry (`0x40000`); `0x13C4E` is the change-notify.

## Verification

- `test.py` drives the real instructions in `rv.py` (40,000 total cases):
  - `0xD0EE` (3,000) and `0xD196` (3,000) — provider slot +72 seeded with a stub; assert the
    read tail args (`0x2000BF38,0,16` and `&snap,0,4`);
  - `0xD104` (15,000) and `0xD14A` (15,000) — random snapshot + record (50% forced match);
    assert the no-change early return (snapshot preserved) vs the update + `0x13C4E` tail, with
    the correct record offsets per function;
  - `0xD190` (2,000) / `0xD1A8` (2,000) — assert the returned pointers `&[gp+232]` / `0x2000BF48`.
  - All pass.

Offline static analysis only; no hardware was accessed.
