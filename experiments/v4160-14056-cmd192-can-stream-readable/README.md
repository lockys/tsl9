# Command 0xC0 (192) — CAN diagnostic-stream control — readable, named C

Firmware side of the "receive CAN" protocol (`HARDWARE-LOG-PROTOCOL.md`). Entry at the 0xC0 arm
of the 0x14056 dispatcher (`0x1447A`). This is directly Tesla-CAN-related: it selects the module's
raw-CAN receive mode.

## Behavior (cmd == 192)
```
s0 = payload record, s2 = payload length, s1 = handle
if (len != 1) -> FILTER (0x147E4)                         // C0 FF FF <ids...> selected IDs
else switch (rec[0]):
  0 -> STOP stream        (0x147AE)                        // C0 00
  1 -> RECEIVE ALL CAN IDs (0x147C6)                       // C0 01
  2 -> PAUSE: report_13ba6(s1,2); reset_12aa0(0/1/2)       // C0 02
  else -> ignore (return)
```
Matches HARDWARE-LOG-PROTOCOL.md (C0 01 receive-all / C0 FFFF filter / C0 00 stop / C0 02 pause).
Raw Tesla CAN IDs are forwarded, not decoded here (see `v4160-tesla-vehicle-signals-readable`).

## Verification
`test.py` drives the real instructions in `rv.py` from `0x1447A` (a1=192) with `s0/s1/s2` seeded
and `rec[0]`/len varied; `0x13BA6`/`0x12AA0` as boundaries and `0x147AE`/`0x147C6`/`0x147E4`/
`0x14098` terminal. 30,000 cases assert each mode's target and, for pause, the exact call
sequence `report_13ba6(s1,2)` + `reset_12aa0(0,1,2)`. All pass. Compiles under
`experiments/compile_check_readable.py`.

Offline static analysis only; no hardware was accessed.
