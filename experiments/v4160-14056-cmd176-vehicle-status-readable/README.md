# Command 0xB0 (176) vehicle-status sub-handler — readable, named C

Readable slice of the TSL9 command **0xB0 = 176** (vehicle-status / telemetry request, the
module's "B0" aggregate) inside the 0x14056 dispatcher. Entry `0x144F8`.

## Behavior (rec[0]==1 case)
```
s0 = record (saved a2), s1 = handle (saved a0)
if (rec[0] == 1) { report_13ba6(s1, 1); notify_13c4e(); return; }
else goto 0x14740     // jump-table dispatch for the other B0 sub-codes
```

## Verification
`test.py` drives the real instructions in `rv.py` from `0x144F8` with `s0`/`s1` seeded and
`rec[0]` varied, `0x13BA6`/`0x13C4E` as boundaries and `0x14740`/`0x14098` terminal. 20,000
cases assert: `rec[0]==1` → `report_13ba6(s1,1)` then `notify_13c4e()` then the shared epilogue;
otherwise the fall-through to the `0x14740` jump table, no calls. All pass. Compiles under
`experiments/compile_check_readable.py`.

## Tesla-vehicle context
B0 is the module's vehicle-status/telemetry request; the vehicle fields it surfaces
(speed/gear/SoC) and their Tesla CAN correspondence are documented in
`experiments/v4160-tesla-vehicle-signals-readable`. This handler is the request plumbing, not a
CAN-signal decoder (the semantic decode is app-side). Offline static analysis only.
