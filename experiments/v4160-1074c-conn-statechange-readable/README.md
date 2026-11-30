# 0x1074C — connection state-change handler

Reconstruction of the original v4.1.60 function at image offset `0x1074C..0x107BE`.

## Behavior

```
0xD272(); 0xB0FC(); 0x820C(0); 0x10032();   // teardown / reset sub-calls
[0x2000BFB4] = 0;                            // clear the rotating counter (shared with 0x106E8 / 0x10630)
[0x2000BFB5] = (uint8_t)state;               // store the new connection state
0x12B24();
if (state != 0) 0x9124(&0x9B36,  1, 500, 0); // arm the signal handler after 500 ticks
0x13D48();
if (state == 6) 0x9124(&0x10630, 1, 20,  0); // arm the rotating packet sender after 20 ticks (tail)
```

On a connection state change the device resets its per-connection subsystems, records the new state
byte, and arms follow-up timers: the signal handler `0x9B36` (the same one `0x1070A` registers)
whenever the state is non-zero, and the rotating packet sender `0x10630` only for state 6. The
scheduled addresses are PC-relative (`auipc 0x10788 + 942 = 0x9B36`, `auipc 0x107AA − 378 = 0x10630`).

## Verification

- `test.py` drives the real instructions from `0x1074C` in `rv.py`, with the seven sub-callees and
  `0x9124` as boundaries, over 20,000 iterations randomizing `state` (hitting `0`, `6`, and arbitrary)
  and the prior counter value. It asserts the full ordered event list — the fixed teardown calls, the
  conditional `0x9124(0x9B36,…)` when `state != 0`, and the tail `0x9124(0x10630,…)` when `state == 6`
  — plus that `[0x2000BFB4]` is cleared and `[0x2000BFB5]` holds the new state byte. All pass.

Offline static analysis only; no hardware was accessed.
