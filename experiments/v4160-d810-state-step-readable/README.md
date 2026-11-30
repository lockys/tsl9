# 0xD810 — pending-state step

Reconstruction of the original v4.1.60 function at image offset `0xD810..0xD866`. A one-shot
state-machine step driven by the pending state byte at `0x2000BF80`: it dispatches the high states
(24 → `0xD7D4(0)`, 25 → `0xF82C`, 26 → `0xD7D4(1)`), latches the low states 1..19 into `0x2000BF6E`,
and in all cases clears the pending state to 0.

## Behavior

`0xD810()`:

- `s = [0x2000BF80]`;
- if `s == 24` `sub_d7d4(0)`; else if `s == 25` `sub_f82c()`; else if `s == 26` `sub_d7d4(1)`;
  else if `1 <= s <= 19` `[0x2000BF6E] = s`;
- `[0x2000BF80] = 0`.

## Verification

- `test.py` drives the real instructions from `0xD810` in `rv.py` over 40,000 iterations with
  `0xD7D4` and `0xF82C` as boundaries. For `s` spanning the dispatch values, the 1..19 range, and
  out-of-range, it asserts the event list, the latched `[0x2000BF6E]` (for 1..19, else unchanged),
  and that `[0x2000BF80]` is always cleared. All pass.

Offline static analysis only; no hardware was accessed.
