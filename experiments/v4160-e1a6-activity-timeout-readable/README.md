# 0xE1A6 — connection-activity timeout monitor

Reconstruction of the original v4.1.60 function at image offset `0xE1A6..0xE20A`. A connection-
activity timeout monitor: when gated in, it requires the link to be connected (`0xD052 == 4`) and
active (`0x8202 != 0`); otherwise it tail-calls the alert pattern `0x9508`. When connected it reads a
time value (`0x81B0`) and, if more than 1999 units have elapsed since the last check (`gp[272]`),
issues a command (`0xD05C(3, 15, 1)`) and arms the conn-mode timer (`0x9FC8`); either way it records
the new time.

## Behavior

`0xE1A6()`:

- if `(uint8)(gp[357] - 1) > 3` return;
- if `sub_d052() != 4` tail `pattern_9508()`;
- if `status_8202() == 0` tail `pattern_9508()`;
- `now = time_81b0()`;
- if `(uint32)(now - gp[272]) > 1999`: `cmd_d05c(3, 15, 1)`; `arm_9fc8()`;
- `gp[272] = now`.

## Verification

- `test.py` drives the real instructions from `0xE1A6` in `rv.py` over 40,000 iterations with
  `0xD052`, `0x8202`, `0x81B0`, `0xD05C`, `0x9FC8`, and `0x9508` as boundaries. Inputs fuzz `gp[357]`,
  `gp[272]`, and the three injected returns (with `now` biased to the `±1999` elapsed boundary). Each
  case's terminal (ret / tail `9508`), ordered event list (including `d05c(3,15,1)` + `9fc8` on
  timeout), and the final `gp[272]` are compared against an independent model. All pass.

Offline static analysis only; no hardware was accessed.
