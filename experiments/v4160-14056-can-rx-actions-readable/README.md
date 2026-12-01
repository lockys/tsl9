# C0 CAN-receive actions — STOP / RECEIVE-ALL — readable, named C

The action bodies the 0xC0 CAN-stream dispatch (`v4160-14056-cmd192-can-stream-readable`) jumps
to. s1 = handle.

```
STOP (C0 00) @0x147AE:        report_13ba6(s1,0); cfg_slot_clear_820c(0); can_rx_stop_1074c(0);
RECEIVE-ALL (C0 01) @0x147C6: report_13ba6(s1,2); can_rx_enable_12a6e(0); (1); (2);
```
`0x12A6E` enables CAN receive on stream slot 0/1/2; `0x12AA0` (pause path) resets them; `0x820C`
clears a config slot; `0x1074C` stops the receive subsystem.

## Verification
`test.py` drives the real instructions in `rv.py` from `0x147AE` and `0x147C6` with `s1` seeded,
the four helpers as boundaries and `0x14098` terminal. 20,000 cases assert the exact call
sequence and arguments for each action. All pass. Compiles under
`experiments/compile_check_readable.py`.

Grounded in `HARDWARE-LOG-PROTOCOL.md` (C0 00 stop / C0 01 receive-all). Raw Tesla CAN IDs are
forwarded by these enables, not decoded here. Offline static analysis only.
