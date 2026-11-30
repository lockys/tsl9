# 0xEE9A — stop the notification pulse pump

Reconstruction of the original v4.1.60 function at image offset `0xEE9A..0xEEDE`. If the notification
pulse pump is active, it cancels the pump timer `0xEE30`, resets the pulse index/count word at
`0x2000BF84`, forces the sequence bit at `0x2000BF8C`, and sends one final notification (`0xEDF2`).
Returns 1 if it was active, 0 otherwise.

## Behavior

`0xEE9A()`:

- `active = *active_ptr_bd50()` (byte at `0x2000BF10`); if `active == 0` return 0;
- `*active_ptr_bd50() = 0`;
- `[0x2000BF84] = 0` (clears the pulse index + count 32-bit word);
- `timer_cancel_90b0(&0xEE30)`;
- `[0x2000BF8C] = 1`;
- `send_edf2()`;
- return 1.

## Verification

- `test.py` drives the real instructions from `0xEE9A` in `rv.py` over 20,000 iterations with
  `0x90B0` (cancel) and `0xEDF2` (send) as boundaries (`0xBD50` runs natively). For random active
  flag, pulse word, and sequence byte, it asserts: when inactive, return 0 and nothing changed; when
  active, return 1, the event list `[cancel(0xEE30), send]`, the cleared active flag, the cleared
  pulse word, and `[0x2000BF8C] == 1`. All pass.

Offline static analysis only; no hardware was accessed.
