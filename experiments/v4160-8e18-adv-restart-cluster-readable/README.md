# 0x8E18 / 0x8E6A — advertising restart + config-set/post

Reconstruction of two small functions following the event handler `0x8C82`.

## Behavior

- **`0x8E18()`** — re-register each active advertising set:
  - if the advertising key `gp[150] != 0xFFFE`, call `provider+380(gp[150])`;
  - if the scan-response key `gp[154] != 0xFFFE`, call `provider+380(gp[154])` (tail).
- **`0x8E6A(v145, v146)`** — `gp[145] = v145; gp[146] = v146;` then tail-call
  `provider+88(gp[144], 1, 2)`.

## Verification

- `0x8E18` — 20,000 iterations in `rv.py`, `provider+380` as a stop; the ordered list of `provider+380`
  key arguments is compared against the model for all four `0xFFFE`/active combinations of `gp[150]`/
  `gp[154]`.
- `0x8E6A` — 20,000 iterations; the tail `provider+88` is a stop. It asserts the tail arguments
  (`gp[144]`, 1, 2) and that `gp[145]`/`gp[146]` were written with the low bytes of the two inputs.
- All 40,000 pass.

Offline static analysis only; no hardware was accessed.
