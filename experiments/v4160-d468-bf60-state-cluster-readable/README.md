# 0xD468 / 0xD472 / 0xD47C / 0xD4E0 / 0xD4EA / 0xD4F4 — 0x2000BF60 state block

Reconstruction of a state block at `0x2000BF60..0x2000BF66` fed from an incoming record by the
change detector `0xD47C`, with getters for each field and a provider read that refills the
`0x2000BF5C` area.

## Behavior

- **`0xD468()`** — `return *(u16*)0x2000BF60;`
- **`0xD472()`** — `return *(u16*)0x2000BF62;`
- **`0xD47C(rec)`**
  ```
  code = (rec[8] == 255) ? (((rec[6] & 7) << 4) | (rec[5] >> 4)) : (rec[9] & 127);
  val  = ((rec[4] & 3) << 8) | rec[3];
  if (*(u8*)0x2000BF64 == code && *(u16*)0x2000BF66 == val) return;   // unchanged
  *(u8*)0x2000BF64 = code; *(u16*)0x2000BF66 = val; tail 0x13C4E;
  ```
- **`0xD4E0()`** — `return *(u8*)0x2000BF64;` (the code field)
- **`0xD4EA()`** — `return *(u16*)0x2000BF66;` (the val field)
- **`0xD4F4()`** — `tail provider[+72](0x2000BF5C, 0, 12);`

`provider[+72]` provider-table read, `0x13C4E` change-notify.

## Verification

- `test.py` drives the real instructions in `rv.py` (44,000 total cases):
  - `0xD468`/`0xD472` (4,000 each) — u16 getters;
  - `0xD47C` (25,000) — random record + state (40% forced match); asserts the `code`/`val`
    derivation (both `rec[8]==255` branches), the no-change early return vs the update +
    `0x13C4E` tail;
  - `0xD4E0` (4,000) / `0xD4EA` (4,000) — byte/u16 getters of the stored fields;
  - `0xD4F4` (3,000) — provider slot +72 stub; asserts read tail args `(0x2000BF5C, 0, 12)`.
  - All pass.

Offline static analysis only; no hardware was accessed.
