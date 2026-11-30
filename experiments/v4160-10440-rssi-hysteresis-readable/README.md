# 0x10440 — signal-level hysteresis ladder

Reconstruction of the original v4.1.60 function at image offset `0x10440..0x10554` (entry `0x10440`
decodes the measurement; `0x10448` is the prologue).

## Behavior

Decodes a signed signal level from the frame and advances a 4-state hysteresis ladder, emitting a
dispatch code on each transition.

```
gp[320] = (((frame[6] & 0x3F) << 8) | frame[5]) - 0x2000;   // signed 16-bit level
if (struct[7] < 0 && 0x10402() <= 30 && (uint16_t)(level+249) > 498) 0xF414();   // extreme-value notify
```

State ladder — deadband ±60, outer thresholds ±200 / ±450 / ±900, all via the guarded-forward helper
`0x1040E` (`v4160-1040e-*`):

| from state | condition | → state | code |
|------------|-----------|---------|------|
| any (≠0) | `|level| ≤ 60` | 0 | 170 |
| 0 | `level < -200` | 1 | 171 |
| 0 | `level > 200` | 1 | 174 |
| 1 | `level < -450` | 2 | 172 |
| 1 | `level > 450` | 2 | 175 |
| 2 (recheck) | `level < -900` | 3 | 173 |
| 2 (recheck) | `level > 900` | 3 | 176 |

After any dispatch the code re-reads the state and, if it reached 2, can chain one more step to state 3
(codes 173/176). States 0/1 inside their band, and state 3, make no transition. This is the classic
rising/falling-edge RSSI debounce: the `level` must cross successively wider thresholds to climb the
ladder, and fall back into the ±60 deadband to reset.

## Verification

- `test.py` drives the real instructions from `0x10440` in `rv.py`, with `0x10402`/`0xF414`/`0x1040E`
  as boundaries, over 20,000 iterations randomizing the two measurement bytes, the `struct[7]` flag,
  the starting state (0..3), and the `0x10402` return. It compares the full ordered event list
  (pre-check gate + every `0x1040E(code)` transition, including the recheck chain) and the final
  `gp[317]` state against an independent model that reproduces the signed 16-bit decode and all
  thresholds. All pass.

Offline static analysis only; no hardware was accessed.
