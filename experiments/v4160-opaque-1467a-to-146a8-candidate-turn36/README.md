# 1467a–146a8 static C candidate

Standalone handwritten candidate, not a source replacement or build/equivalence proof. Reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, PC = file offset + 0x8000; formal source is `src/native/receive/ota_dispatch_1467a.inc`. The local probe pins both whole actual files and `candidate.c` before, at snapshot, and after checks. Its frozen bytes include the excluded JAL. It imports no previous experiment. Reviewed prior `v4160-opaque-14682-branch-turn27`, `v4160-opaque-14686-independent-ledger-turn34`, `v4160-opaque-14686-branch-candidate-turn34`, `v4160-opaque-14696-independent-ledger-turn35`, and `v4160-opaque-14696-common-candidate-turn35`.

## Independent static transcription

Little-endian raw values, read from the frozen contiguous 50 bytes; instructions are RV32, compressed registers x8 + the three-bit field. No claim these bytes are reachable or executed.

| PC | raw | decoded operation |
|---|---|---|
| 1467a | 02614683 | lbu x13,38(x2) |
| 1467e | 4721 | c.li x14,8 |
| 14680 | 4785 | c.li x15,1 |
| 14682 | 00e69a63 | bne x13,x14,+20 -> 14696 |
| 14686 | 02d14783 | lbu x15,45(x2) |
| 1468a | 02c14703 | lbu x14,44(x2) |
| 1468e | 07a2 | c.slli x15,8 |
| 14690 | 8fd9 | c.or x15,x14 |
| 14692 | 3ff7f793 | andi x15,x15,1023 |
| 14696 | 4716 | c.lwsp x14,68(x2) |
| 14698 | fffc06b7 | lui x13,0xfffc0 |
| 1469c | 0ff68693 | addi x13,x13,255 |
| 146a0 | 8f75 | c.and x14,x13 |
| 146a2 | 07a2 | c.slli x15,8 |
| 146a4 | 8fd9 | c.or x15,x14 |
| 146a6 | c2be | c.swsp x15,68(x2) |
| 146a8 | e43f80ef | jal x1,-29118 -> d4ea, **excluded** |

Branch bit check independent of prior scripts: `00e69a63` has opcode bits 6:0 `0x63`, funct3 bits 14:12 `1`, rs1 bits 19:15 `13`, rs2 bits 24:20 `14`; B immediate bits [12|11|10:5|4:1] = [0|0|000000|1010], yielding +20 bytes, based on branch PC 14682, not fallthrough PC 14686. Thus unequal skips the two byte loads and arithmetic; equal takes them. At join, C.LWSP rd bits 11:7 are 14 and its encoded stack immediate is 68; C.SWSP rs2 bits 6:2 are 15 and stack immediate 68. JAL is included solely as boundary evidence.

## Contract and access ordering

`struct registers_1467a` explicitly carries x2, x13, x14, x15 in and out; x2 is unchanged, and entry x13/x14/x15 are overwritten. All other registers are unchanged and need not be supplied; JAL and x1 changes are outside scope. `frame[0]` corresponds to entry x2. Frame is at least 72 accessible bytes, writable at 68–71, disjoint from the state object, with aligned nonwrapping target x2+68 and valid nonwrapping byte addresses. It represents little-endian ordinary RAM; no asynchronous observer, concurrent access, MMIO, volatile semantics, faults or target word-access atomicity are modeled. Neither target access width nor physical bus transactions are reproduced by byte accesses; this candidate is not valid for volatile/device memory. C sequencing orders the observable byte operations under these assumptions; no assumption is made about machine-level bus order.

Target instruction access order: read byte 38; if byte equals 8, read byte 45 then byte 44; read one 32-bit word at 68; write one 32-bit word at 68. The candidate assembles and writes that word as bytes in ascending order. It deliberately does not claim that these four C accesses reproduce a target word transaction. On unequal path x15 is 1 before the shared shift; on equal path it is `(frame[45]*256 + frame[44]) & 1023`. Join yields x13=0xfffc00ff, x14=word & x13, x15=(prior x15 << 8) | x14 modulo 2^32. No validity, input values, branch outcome, callee behavior, reachability or preceding effects are inferred.

Requires ISO C with `uint8_t`, `uint32_t`, `uintmax_t` and CHAR_BIT=8. Shifts first cast to unsigned `uintmax_t`, then narrow to uint32_t, avoiding signed integer-promotion overflow even on unusual implementations; right shifts likewise use unsigned values. No compilation or execution of C or target simulation was performed.

## Reproduction and limitations

Run indexed `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-opaque-1467a-to-146a8-candidate-turn36/probe.py`, and again with `-O -B`. Both always exit 1 with global `passed: false`; `bounded_static_checks_passed` only reports local guards. Probe checks exact bytes, independent branch fields, source sequence and candidate shift/width guards, flips every actual window bit, and tests actual source/candidate byte changes against their precise guards. It attempts every post-pin even on unexpected failure. Exact identity and syntactic guards do not establish C semantics or compiler output.
