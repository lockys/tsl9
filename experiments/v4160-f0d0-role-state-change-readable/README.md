# 0xF0D0 — connection-role state-change handler

Reconstruction of the original v4.1.60 function at image offset `0xF0D0..0xF148`. It classifies the
high nibble of `conn[4]` into a 1-bit state via a bitmask (`0x6ADA`) over the valid roles, and on a
change latches it at `0x2000BFA7` and emits an event code through `0x167A6` (93 when becoming active,
92 when becoming inactive), running extra handlers per transition.

## Behavior

`0xF0D0(conn)`:

- `role = conn[4] >> 4`;
- if `(uint8)(role - 1) > 14` return (role must be `1..15`);
- `new = (role == 15) ? 0 : (((1 << role) & 0x6ADA) ? 1 : 0)`;
- if `[0x2000BFA7] == new` return (no change);
- `[0x2000BFA7] = new`;
- if `new != 0`: `sub_b254(0)`; `sub_de82(100)`; tail `dispatch_167a6(93)`;
- else: if `role != 10 && role != 15` call `sub_b520()`; tail `dispatch_167a6(92)`.

## Verification

- `test.py` drives the real instructions from `0xF0D0` in `rv.py` over 40,000 iterations with
  `0xB254`, `0xDE82`, `0xB520`, and `0x167A6` as boundaries. For every `conn[4]` byte and the prior
  state, it asserts the terminal (ret / `167a6(92|93)`), the ordered sub-handler events, and the
  final `[0x2000BFA7]`. All pass.

Offline static analysis only; no hardware was accessed.
