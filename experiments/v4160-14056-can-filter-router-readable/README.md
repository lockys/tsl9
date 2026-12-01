# C0 FILTER prefix guard + mode router (0x147E4) — readable, named C

Reached from the 0xC0 CAN-stream dispatch when payload length != 1 (`C0 FF FF <mode>`
selected-ID receive; HARDWARE-LOG-PROTOCOL.md). s0 = record, s1 = handle.

```
if (rec[0]!=0xFF || rec[1]!=0xFF) -> 0x1491A           // require FF FF filter prefix
report_13ba6(s1, 2); can_filter_begin_1070a();
mode = LE16(rec[2..3]):
  0x1000 -> 0x1482E (stream slot 1)
  0x2000 -> 0x14838 (stream slot 2)
  0      -> 0x14812 (slot 0 + reset 1/2 + notify 188)
  else   -> 0x14848 (multi-ID filter loop)
```

## Verification
`test.py` drives the real instructions in `rv.py` from `0x147E4` with `rec[0..3]`/`s1` seeded,
`0x13BA6`/`0x1070A` as boundaries and the five routing targets terminal. 40,000 cases assert
the prefix guard and the mode→target routing, plus `report_13ba6(s1,2)` on the valid path. All
pass. Compiles under `experiments/compile_check_readable.py`.

The per-mode slot bodies and the 0x14848 multi-ID loop are separate; C0 forwards raw Tesla CAN
frames and does not decode IDs here. Offline static analysis only.
