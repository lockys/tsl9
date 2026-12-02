# V4.1.60 0x4004c predecessor write scan

Offline static byte-pattern search only. It does not execute or simulate the target, access hardware, or use an external disassembler. Run:

```
python -B experiments/v4160-4004c-predecessor-write-scan/test_scan.py
python -B -O experiments/v4160-4004c-predecessor-write-scan/test_scan.py
python -B experiments/v4160-4004c-predecessor-write-scan/scan.py
python -B -O experiments/v4160-4004c-predecessor-write-scan/scan.py
```

The last two deliberately exit 1 and print `overall: false`. The input is the pinned 76,800-byte `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, mapped at `[0x8000,0x1ac00)`; 0x4004c is outside this image. The script rejects changed length or digest. Prior short survey: [slot provenance](../v4160-4004c-slot-provenance/README.md).

## Defined pattern coverage

All 38,399 halfword-aligned offsets with four bytes available are separately considered as potential instruction starts, including data and interiors of 32-bit instructions. Each seed is 32-bit RV32 `LUI rd,imm20` or `AUIPC rd,imm20`, rd != x0. AUIPC uses the assumed mapped seed PC. Up to six subsequent 32-bit ADDIs may propagate/copy constants, including x0 and signed immediates; a write from an unknown source invalidates the destination, while other known registers remain known. An SW with a known base and signed S-immediate is the terminal, and its exact starting address must equal 0x4004c modulo 2^32. Total length is at most eight instructions including seed and store. Any non-ADDI before the terminal SW, including any control transfer, compressed instruction, unknown encoding or other store, immediately stops that path. This is a conservative local syntactic block assumption, not proof of a real basic block: incoming branch targets and actual instruction boundaries are not established.

| Pattern | seed offsets | encountered SW endpoints | exact-address candidates |
|---|---:|---:|---:|
| LUI → 0–6 ADDI → SW | 593 | 6 | 0 |
| AUIPC → 0–6 ADDI → SW | 1168 | 38 | 0 |

Counts refer only to these explicit syntactic patterns and this mapped BIN, not a percentage of all writers. The JSON records every hit with its raw bytes if present. The lack of hits cannot establish absence of writes.

## Independent checks and blind spots

The fixed raw image sample at 0x82a8 `b707040003a3c704` is independently interpreted as LUI a5,0x40 followed by LW t1,76(a5), not SW; it is a barrier. Hand-encoded positive fixtures cover LUI and AUIPC, ADDI and direct SW; negatives alter the store offset, insert an unknown-register clobber, branch or compressed halfword, and test both sides of the eight-instruction limit. Tests check the pinned data and inventory, hash mutation and truncation under ordinary Python and `-O`; no assertions are optimized away. Fixtures and this narrow sample are not an independent full decoder proof.

Excluded: longer paths; other arithmetic, register-producing instructions or unknown clobbers; compressed instructions and compressed stores; any non-ADDI neutral instruction; other store widths and stores overlapping but not starting at the slot; paths crossing branches, calls, jumps or multiple blocks; dynamic or memory-loaded values; aliases, indirect stores, bulk copy and DMA; alternate image mappings, other images, resident code, interrupts and runtime/self-modified code. Illegal, data, unreachable, and misaligned-to-real-stream patterns can produce false positives. Control-flow collisions into the middle of a proposed sequence are not globally resolved. Even valid local sequences would be candidates, not proof of execution, installed slot contents, or actual writes.
