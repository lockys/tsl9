# DND (免打擾) pending-request selector — readable C (slice 1)

First readable/named slice of the TSL9 **免打擾 (Do Not Disturb)** feature for goal "完全可讀化".

## What this is
The request-code selector at `0xA2D2..0xA2E2`, the tail inside the already-reconstructed
`0xA204` DND handler ([v4160-a204-indicator-readable](../v4160-a204-indicator-readable)). It
mirrors the project's own DND model (`experiments/tsl9-contract-model/src/dnd_actions.c ::
select_pending`), here de-abstracted into direct, named C.

```
value = [gp+178] (0x200040B2)             // DND toggle/parity flag
request = (branch == 3) ? (value ? 10 : 12)
                        : (value ? 11 : 9);
tail -> command latch 0xB6EA
```

Request codes {9,10,11,12} are the TSL9-internal DND request values forwarded to the latch.
(The `branch==0` arm, codes {1,3}, lives earlier in the same handler and is a later slice.)

## Verification
`test.py` drives the real instructions in `rv.py` from `0xA2D2` (a4=branch, `[gp+178]`=value),
stopping at the `0xB6EA` latch tail. 20,000 random cases assert `a0` == the mapping above. All
pass. The C compiles under `experiments/compile_check_readable.py`.

## Evidence discipline / Tesla-CAN note
These are the **TSL9 module's internal DND request codes**, grounded in the firmware and the
project's DND contract. They are **not** decoded Tesla vehicle CAN-bus signals. There is no
TSL9-specific Tesla CAN signal spec available (memory and repo hold only the firmware DND
contract and APK command mapping). The user-suggested reference
`hypery11/flipper-tesla-fsd` (and its opendbc basis) is a **different, direct-CAN device**
(Flipper/ESP32 over OBD-II/X179) with no "Do Not Disturb" signal and no TSL9/非凡 content, so it
cannot be used to name these codes as Tesla CAN signals without unverified speculation (which the
project forbids). Where TSL9 genuinely surfaces Tesla vehicle fields (the B0 speed/gear/SoC
aggregate, per `tsl9-morphe/tsl9-updater/LIVE-CAN.md`), those remain the groundable
correspondence for a future slice.

Offline static analysis only; no hardware was accessed.
