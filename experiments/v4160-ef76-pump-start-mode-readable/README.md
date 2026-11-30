# 0xEF76 — notification pump mode-start

Reconstruction of the original v4.1.60 function at image offset `0xEF76..0xF014`. It starts the
notification pulse pump in a given mode: it first stops any running pump (`0xEE9A`); if one was
running it just returns. Otherwise it records the mode, selects a per-mode flash delay table and
pulse count, resets the pump counters, and schedules the pump `0xEE30` to start in 20 units.

## Behavior

`0xEF76(mode)`:

- `r = stop_ee9a()`; if `r != 0` return (a pump was running, now stopped);
- `flag = (mode + 1) & 0xFF`; `[0x2000BF10] = flag`;
- select by `flag`: `1 → (table 0x1A430, count 17)`, `2 → (0x1A454, 17)`, `3 → (0x1A478, 53)`,
  else return;
- `[0x2000BF88] = table`; `[0x2000BF86] = count`; `[0x2000BF84] = 0`; `[0x2000BF8C] = 0`;
- tail `scheduler_add_9124(&0xEE30, 0, 20, 0)`.

## Verification

- `test.py` drives the real instructions from `0xEF76` in `rv.py` over 30,000 iterations with
  `0xEE9A` (injected `r`) and `0x9124` as boundaries (`0xBD50` runs natively). Inputs fuzz `mode`
  (biased to `0..3`) and the stop return. Each case asserts the `stop` call, and — on the start path
  — the `[0x2000BF10]` flag, the per-mode table pointer / count, the reset index / seq byte, and the
  exact tail schedule `(0xEE30, 0, 20, 0)`; on the already-running or unsupported-mode paths it
  asserts the early return. All pass.

Offline static analysis only; no hardware was accessed.
