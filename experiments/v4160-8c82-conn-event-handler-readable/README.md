# 0x8C82 — connection / advertising event handler

Reconstruction of the original v4.1.60 function at image offset `0x8C82..0x8E16`. The second
argument is a bitmask of pending events; the routine services the **lowest set bit among bits 0..5**,
performs that event's action sequence, and returns the mask with that one bit cleared (callers loop
until it returns 0). `handle` = first argument.

## Behavior (per serviced bit)

| bit | actions | returns |
|-----|---------|---------|
| 0 (`1`)  | `0x8B6E(0)`; `provider+88(handle, 2, 2)` | `events ^ 1` |
| 1 (`2`)  | build a 26-byte beacon record (fixed bytes + rolling `gp[140]` seq at [7] and `gp[145]` at [8], then `gp[140]++`); `provider+372(774, 26, rec)`; `provider+340(3, 40)`; `provider+340(4, 40)`; `provider+88(handle, 4, 2)` | `events ^ 2` |
| 2 (`4`)  | `0x8B6E(1)`; `provider+88(handle, 8, gp[146] ? 3200 : 800)` | `events ^ 4` |
| 3 (`8`)  | `0x8B6E(0)`; `provider+88(handle, 16, 2)` | `events ^ 8` |
| 4 (`16`) | `provider+372(774, 13, &rodata@0x19DEC)`; `provider+340(3, 160)`; `provider+340(4, 160)`; `provider+88(handle, 32, 2)` | `events ^ 16` |
| 5 (`32`) | if `gp[150] == 0xFFFE` or `gp[154] == 0xFFFE` → `0x8B6E(1)` | `events ^ 32` |
| none | — | `0` |

The 26-byte beacon record is
`02 01 06 10 FF 54 45 [gp140] [gp145] BF AA FF×9 05 09 54 53 4C 39`.

## Verification

- `test.py` drives the real instructions from `0x8C82` in `rv.py` over 15,000 iterations with
  **boundary call-recording** (`provider+88/+340/+372`, `0x8B6E` are stops; returns are unused by the
  control flow). For each random event mask (0..127) and random `gp[140]/gp[145]/gp[146]/gp[150]/gp[154]`
  it compares: the return value, the full ordered event list with every argument, the complete
  26-byte beacon payload captured from the `provider+372` pointer (including the `gp[140]`/`gp[145]`
  bytes), and the post-increment of `gp[140]`. All pass.

Offline static analysis only; no hardware was accessed.
