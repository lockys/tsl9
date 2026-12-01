# 0xB1B6 / 0xB220 — notify-field consume + advance

Reconstruction of a pair that operate on the control byte `[gp+198]`: bit7 is a "pending"
marker and the low bits select a 3-state sub-field.

## Behavior

- **`0xB1B6(rec)`** — consume a pending update:
  ```
  v = [gp+198];
  if (!(v & 0x80)) return;                      // no pending update
  nv = v & 0x7F;  [gp+198] = nv;
  if (nv <= 1)      rec[3] = (rec[3] & ~0x1C) | ((nv & 7) << 2);
  else if (nv == 2) rec[3] = (rec[3] & ~0x1C) | 0x18;   // nv>=3: rec[3] unchanged
  rec[9] += 16;
  rec[10] = checksum_ed00(rec, 7);
  tail 0x12A08(rec);
  ```
- **`0xB220()`** — advance + re-arm:
  ```
  [gp+198] = ((([gp+198] & 0x7F) + 1) % 3) | 0x80;
  tail 0x9454(1);
  ```

`0xED00` checksum, `0x12A08` record forward (tail), `0x9454` select.

## Verification

- `test.py` drives the real instructions in `rv.py` (50,000 total cases):
  - `0xB1B6` (40,000) — random `[gp+198]`, `rec[3]`, `rec[9]`, checksum; asserts the
    no-pending early return, the `[gp+198]` clear, the `rec[3]` stamp per sub-field (incl.
    unchanged for nv>=3), the `rec[9] += 16` bump, the `checksum_ed00(rec, 7)` call, the
    `rec[10]` store, and the `0x12A08(rec)` tail;
  - `0xB220` (10,000) — asserts the mod-3 advance with the pending marker re-set and the
    `0x9454(1)` tail.
  - All pass.

Offline static analysis only; no hardware was accessed.
