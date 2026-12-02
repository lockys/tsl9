# Isolated previous-branch continuation

Offline conditional candidate only. This starts with caller-supplied 32-register state at `0x2000018c`, not with the real entry. The existing bounded entry permits at most one iteration and has `a5 == t3` at the join, so the preceding `beq` normally takes `0x200001ae`; this isolated state is not evidence of reachability or device behavior.

| PC | Bytes | Candidate operation |
|---|---|---|
| 2000018c | 37350020 | `lui a0, 0x20003` |
| 20000190 | 03250519 | `lw a0, 400(a0)` |
| 20000194 | 630df500 | `beq a0, a5, 0x200001ae` |

The source flash address is `0x40380 + PC - 0x20000110`. Load is a single aligned four-byte little-endian read at `0x20003190`, with exact width required; no writes. The loaded word is compared as 32 bits, including zero and high-bit values. Equal stops at `0x200001ae`, unequal at `0x20000198`; the branch itself is traced. Register a0 is overwritten by LUI before the read, then by the read; all other registers remain unchanged. Aliasing with a5 as a *value* is tested; memory at the load address is not written. Backend faults, including short/long reads, leave PC at the load, preserve the LUI and prior trace, and retain any backend effects. An unaligned effective address is rejected before backend access; the fixed unmutated address is aligned.

No Xwchc operation is executed in this segment. The unequal destination `0x20000198` is conditional `qk.c.lhu a0, 6(a3)` (`ea22`), whereas the evidence records the standard-decoder alternative `fld ft5, 152(sp)`; execution beyond the branch is expressly out of scope. Earlier join Xwchc interpretations remain conditional, not independently established by this isolated continuation.

Tests compare evidence bytes and flash mapping, independent operation/branch expectations and boundary cases, full register/trace/event/memory snapshots, backend faults and ledger mutations with upstream validation isolated. The OPS mutation/readback checks alone only establish that the decoder returns the altered tuple; they are not an execution-semantic test. This particular executor consumes `OPS` during execution (rather than hard-coding the operations), but that readback alone would not prove it. Separately, tests compile in-memory mutated copies of the executor source and run the same independent full-state oracle against changed LUI, load endianness, branch condition/target and trace; each mutant must be detected. The wrong-LUI address is mapped to the same value, so its changed read event is necessary to detect it: a0's intermediate LUI value is overwritten on successful load and cannot be distinguished from the final registers alone. On a load fault it remains observable. Backend tests also change a mapped byte before raising or returning short data, and verify that effect survives with the fault PC, all registers, events and trace.

Run from this directory with `python -B -m unittest test_heap_release_prev_branch` and `python -B -O -m unittest test_heap_release_prev_branch`.
