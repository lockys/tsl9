# 0x8a56 branch successors: bounded static evidence

**Correction:** the actual first branch is `bltu`, not `bgeu`: bytes `63 e9 d7 10` have opcode 0x63 and funct3 **110**. `bgeu` requires funct3 111. The prior turn43 label is incorrect; this experiment does not modify it. Under the stated instruction-boundary assumptions:

| PC | bytes (little endian) | decoded instruction |
|---|---|---|
| 0x14738 | ef40efb1 | `jal x1, -48354` → 0x8a56 |
| 0x8a56 | 9307f040 | `addi x15, x0, 1039` |
| 0x8a5a | 63e9d710 | `bltu x15, x13, +274` → 0x8b6c, fallthrough 0x8a5e |
| 0x8a5e | 0111 | `c.addi x2, -32` |
| 0x8b6c | 8280 | `c.jr x1` (compressed `ret`) |

These are decoded first instructions at the two syntactic successors only. The branch condition is an unsigned less-than comparison; no path is followed, no entry or successor is asserted reachable, and no return, register values beyond the local addi, or execution behavior is established. The exact pinned source caller instruction and relocation are checked, not merely a label. BIN base is 0x8000. Full BIN and source SHA-256 and byte equality are checked before/after, including validation and argument failures. The CLI intentionally reports `passed: false` and exits 1 even when `static_checks_passed` is true. No compiler, target execution, ISA simulation or hardware is involved.

Tests use an independent bit-string field decoder and explicit signed branch-bit deltas on all 32 single-bit mutations of the actual branch, including rejection of unsupported encodings. Test and CLI checks under normal and optimized Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-branch-successors-turn44 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-branch-successors-turn44 -v
```
