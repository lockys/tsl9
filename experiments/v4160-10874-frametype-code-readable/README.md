# 0x10870 — frame-type → action code

Reconstruction of the original v4.1.60 function at image offset `0x10870..0x108D6` (entry `0x10870`
loads `ptr[3]`; `0x10874` is the prologue).

## Behavior

Maps a frame's type byte (`ptr[3]`, tested by priority) to an action code, arms a 600-tick follow-up
timer for every coded type except the default, and forwards the code to `0x106C0`:

| condition (first match) | code | timer |
|-------------------------|------|-------|
| `ptr[3] & 16` | 83 | yes |
| `ptr[3] & 4`  | 84 | yes |
| `ptr[3] & 64` | 85 | yes |
| `ptr[3] & 1`  | 86 | yes |
| `ptr[4] & 1`  | 87 | yes |
| otherwise     | 82 | no |

The timer is `0x9124(&0x106E0, 0, 600, 0)` (`0x106E0` = the `0x106C0(82)` entry); the final
`0x106C0(code)` is a tail call. The code numbers (82..87) are the action identifiers this subsystem
forwards through `0x106C0` → `0xEBAC`.

## Verification

- `test.py` drives the real instructions from `0x10870` in `rv.py`, with `0x9124` and `0x106C0` as
  boundaries, over 20,000 iterations randomizing `ptr[3]` and `ptr[4]`. It asserts the priority-decoded
  code, the conditional `0x9124(0x106E0, 0, 600, 0)` (present for all coded types except 82), and the
  tail `0x106C0(code)`. All pass.

Offline static analysis only; no hardware was accessed.
