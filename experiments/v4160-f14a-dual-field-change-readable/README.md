# 0xF14A — dual-field connection state-change handler

Reconstruction of the original v4.1.60 function at image offset `0xF14A..0xF1C0`. It checks two
1-bit connection fields (`conn[3] & 1` and `(conn[9] >> 5) & 1`); on a change of the first it runs
the notify path (`0xE20C` when it clears, then `0x17BC4` and an `0x167A6` event code 82/83); on a
change of the second it latches the new value into two state bytes. Both checks run per call.

## Behavior

`0xF14A(conn)`:

- `f1 = conn[3] & 1`; if `[0x2000BF95] != f1`:
  - `[0x2000BF95] = f1`; if `f1 == 0` call `sub_e20c()`; `sub_17bc4(f1)`;
    `dispatch_167a6(f1 == 0 ? 83 : 82)`;
- `f2 = (conn[9] >> 5) & 1`; if `[0x2000BF93] != f2`: `[0x2000BF93] = f2`; `[0x2000BF94] = f2`.

## Verification

- `test.py` drives the real instructions from `0xF14A` in `rv.py` over 40,000 iterations with
  `0xE20C`, `0x17BC4`, and `0x167A6` as boundaries. For random `conn[3]`/`conn[9]` and the three
  prior state bytes, it asserts the ordered event list for field 1 and the final three state bytes
  (`0x2000BF95`, `0x2000BF93`, `0x2000BF94`) against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
