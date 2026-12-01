# DND (免打擾) pending-request selector — readable, named C (complete)

Readable/named reconstruction of the complete TSL9 **免打擾 (Do Not Disturb)** request-code
selector, for goal "完全可讀化".

## What this is
The request selector at `0xA26E..0xA2E2`, inside the already-reconstructed `0xA204` DND handler
([v4160-a204-indicator-readable](../v4160-a204-indicator-readable), verified 60k). It mirrors the
project's own DND model (`experiments/tsl9-contract-model/src/dnd_actions.c :: select_pending`),
de-abstracted into direct, named C.

Named fields (V4.1.60 gp offsets): `g_dnd_branch=[gp+180]`, `g_dnd_blocked=[gp+174]`,
`g_dnd_value=[gp+178]`.

```
branch == 0 : if (blocked) no request; else request = value ? 3 : 1
branch == 3 : request = value ? 10 : 12
else        : request = value ? 11 : 9
request -> tail command latch 0xB6EA
```

## Verification
`test.py` drives the real instructions in `rv.py` from `0xA26E` with `[gp+180]/[gp+174]/[gp+178]`
seeded; 40,000 random cases assert the full mapping (all codes {1,3,9,10,11,12}) and the
base-class-blocked no-request path (control reaches the ret epilogue, no latch). All pass. The C
compiles under `experiments/compile_check_readable.py`.

## Evidence discipline / Tesla-CAN note
These are the TSL9 module's **internal DND request codes**, grounded in the firmware and the
project DND contract — **not** decoded Tesla vehicle CAN-bus signals. No TSL9-specific Tesla CAN
spec exists in memory/repo. The user-suggested `hypery11/flipper-tesla-fsd` (opendbc) reference
is a different, direct-CAN device (Flipper/ESP32 over OBD-II/X179) with no "Do Not Disturb"
signal and no TSL9/非凡 content, so it is not used to name these codes. The groundable
Tesla-vehicle correspondence in TSL9 is the module's B0 speed/gear/SoC aggregate
(`tsl9-morphe/tsl9-updater/LIVE-CAN.md`) — a future slice.

Offline static analysis only; no hardware was accessed.
