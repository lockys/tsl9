# 0x82a8 raw direct-transfer survey

Offline, read-only scan of the actual `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. File offset 0 maps to PC 0x8000. The complete BIN is read and compared before/after; the initial and final hashes are pinned. No target execution, emulation, hardware, compiler, or source/old-run modification.

Run `python -B experiments/v4160-slot-82a8-callers-turn25/survey.py` and again with `-O`. Both deliberately report global `passed: false` and exit 1 even when `bounded_checks_passed` is true. Run `python -B experiments/v4160-slot-82a8-callers-turn25/test_survey.py` and again with `-O` for synthetic signed minimum/maximum and 32-bit target-wrap cases for both formats, actual BIN candidate opcode/immediate bit mutations, actual BIN C.JAL-pattern opcode/immediate mutations, full-file pre/post and both CLI modes. Tests exercise raw decoders, not firmware execution.

At each even file offset the scanner independently checks a complete 4-byte little-endian JAL (opcode 0x6f, every rd including x0) and a complete 2-byte RV32 C.JAL (quadrant 1, funct3 001, implicit rd=x1). JAL immediate is sign-extended `inst[31]:inst[19:12]:inst[20]:inst[30:21]:0`; C.JAL is `inst[12]:inst[8]:inst[10:9]:inst[6]:inst[7]:inst[2]:inst[11]:inst[5:3]:0`. The signed displacement is added to PC modulo 2^32. Candidates are filtered to target 0x82a8; a final incomplete 32-bit word is not read. This is not instruction-stream disassembly.

## Exact raw candidates

Each target is `0x82a8`, outside the historical dispatcher opaque carrier `[0x14056,0x14c8a)`; the source PC classification below is additional context, not an assertion of code. This carrier interval is a historical inventory boundary, not a claim that its current build still selects opaque code. Every result is JAL; no C.JAL bitpattern targets 0x82a8 in this scan. All rd=x1 except 0x150a2, rd=x0 (a non-linking transfer if executed).

| PC | little-endian bytes | source PC in carrier |
|---|---|---|
| b600 | efc09fca | no |
| c7d0 | efb09fad | no |
| c838 | efb01fa7 | no |
| d7e2 | efa07fac | no |
| ed7e | ef90afd2 | no |
| edfc | ef90cfca | no |
| f4da | ef80ffdc | no |
| f584 | ef805fd2 | no |
| fd48 | ef800fd6 | no |
| fdcc | ef80cfcd | no |
| 14572 | ef307fd3 | yes |
| 1459c | ef30dfd0 | yes |
| 145e2 | ef307fcc | yes |
| 14632 | ef307fc7 | yes |
| 1465c | ef30dfc4 | yes |
| 14676 | ef303fc3 | yes |
| 14770 | ef309fb3 | yes |
| 14e6c | ef30cfc3 | no |
| 14ff2 | ef306fab | no |
| 1506e | ef30afa3 | no |
| 150a2 | 6f306fa0 | no |
| 15166 | ef302f94 | no |
| 151bc | ef30cf8e | no |
| 15204 | ef304f8a | no |
| 15234 | ef304f87 | no |
| 152c0 | ef209ffe | no |
| 17d10 | ef008fd9 | no |
| 17e20 | ef008fc8 | no |
| 1827a | ef00ef82 | no |
| 1836a | eff0fef3 | no |
| 184c6 | eff03ede | no |

These 31 are **raw bitpatterns**, potentially overlapping other instructions or data: no instruction boundaries, code, reachability, CFG, ABI, or actual callers are established by the scan. Previous work on 145e2 is conditional on its stated entry/frame assumptions; presence of 145e2, 14632 and 1465c here confirms only their raw encodings and decoded targets. This is not a count of indirect calls, AUIPC/JALR sequences, aliases, dynamic slot users, or all possible transfers to 82a8; C.JAL interpretation is RV32-specific.
