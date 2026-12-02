# Zero-payload tail: jump boundary (v4.1.60)

This is an offline, finite synthetic-RAM experiment, not a claim of reachability or device execution. `scan_match_zero_jump.py` reuses the existing zero-payload tail, then models exactly one more instruction; it does not execute the provider or fetch the target. Earlier scan/prefix history is not included in the returned tail events or trace and is not claimed complete.

## Evidence and semantics

`code_from_bin` delegates identity checks to the existing tail: 76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, and the actual bytes at each tail instruction. At virtual address `0x910e` (file offset `0x110e`, base `0x8000`) the two little-endian bytes are `02 83`, i.e. RV32C `c.jr t1`, expanding to `jalr x0, 0(x6)`. The provider pointer is loaded into x6 from synthetic memory at `0x4005c` by `0x9106`; the jump sets PC to `x6 & 0xfffffffe`. The destination register is x0, so there is no link: ra/x1 remains the value restored at `0x90ee`, not `0x9110`. All registers, RAM and memory events are unchanged by the jump itself; the trace appends `0x910e`. No assertion is made about target mapping, instruction fetch, alignment beyond clearing bit zero, executable permissions or behavior after the transfer.

The earlier tail has already checked the jump bytes before handing off. Memory faults retain that tail's fault snapshots, including partial prior stores and attempted events; no target-fetch fault is modeled. The input memory is copied by the tail.

## Verification

Run from this directory with the project's Python environment:

```text
python -m unittest test_scan_match_zero_jump
python -O -m unittest test_scan_match_zero_jump
```

Tests connect existing scan and prefix fixtures to the zero tail and compare the whole resulting state with the independent existing tail oracle plus the one-instruction rule. They cover all 15 slots, artificial even/odd pointer values including zero and 32-bit extremes, a real memory alias where the first store overwrites the pointer before its load, byte-wise missing/denied memory faults and snapshots, BIN/instruction mutations, and mutations for omitted low-bit clearing, an erroneous ra link, and the wrong source register. These artificial pointers are test inputs, not evidence of real provider addresses or reachable execution.
