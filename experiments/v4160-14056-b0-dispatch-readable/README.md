# B0 (0xB0=176) vehicle-status sub-dispatch (0x14512) — readable, named C

The vehicle-status command's sub-command router inside the 0x14056 dispatcher. `rec[0]` (0..4)
selects a sub-handler via a 5-entry jump table of self-relative offsets at `0x1A6A4`; `rec[0] > 4`
returns.

```
rec[0] > 4 -> return (0x14098)
else jump table[rec[0]]:
  0 -> 0x1452E : report_13ba6(s1,0); x_12ad0(0)
  1 -> 0x1453E : report_13ba6(s1,3); x_12ad0(2)
  2 -> 0x1454A : report_13ba6(s1,3); provider status read + snapshot build
  3 -> 0x1473E : status sub-handler
  4 -> 0x14748 : status sub-handler
```

## Verification
`test.py` drives the real instructions in `rv.py` from `0x14512`, **seeding the jump table at
0x1A6A4** (the firmware reads it as data via `lw`), with the 5 targets and `0x14098` as stops.
20,000 cases over `rec[0]` 0..4 and out-of-range assert the `jr` lands at the correct
sub-handler, or returns for `rec[0] > 4`. All pass. Compiles under
`experiments/compile_check_readable.py`.

B0 is the module's vehicle-status/telemetry request; the reply fields (gear/speed/SoC/odometer)
and their Tesla CAN correspondence are in `experiments/v4160-tesla-vehicle-signals-readable`.
Offline static analysis only.
