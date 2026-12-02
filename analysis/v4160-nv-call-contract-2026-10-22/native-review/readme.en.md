# Independent compiler contract review of five genuine ASM calls

[Traditional Chinese](readme.zh-TW.md)

This round repairs two ASM clobber declarations in the unused quarter function. Actual unlock/erase write A1; the new owned C overlay declares A1 at both calls. Old source, seals and the ordinary compiler profile remain unchanged. Every byte of all eight actual C/C++ functions and all ten relocations matches the genuine old object. This is a declaration repair, not a new feature or proof of original ABI/physical compatibility.

The checker does not use producer replay as its verdict. It reads the new object, local archived old object/IR, complete LLVM disassembly and IR directly. Old-object and per-function fingerprints were independently obtained from the genuine old native.o. No old W receipt identity/path is required; fresh D/P receipts can use their self-contained local baseline archives.

| Actual callee | Own-written GPRs derived from raw fields | New declaration |
| --- | --- | --- |
| unlock 18E98 | A1, A3, A4, A5 | A1 added; all covered |
| status 18E90 | A5 | covered |
| erase 18EC4 | A0, A1, A3, A4, A5 | A1 added; all covered |
| program 18EF2 | A0, A2, A3, A4, A5, A6 | covered; input-only A1 is actually preserved |
| lock 18EB6 | A3, A4, A5 | covered |

`contracts.py` parses actual emitted outputs, inputs, clobbers and memory declarations, then compares them with independently decoded actual callee destination sets. Each admitted callee is a closed machine leaf. The JAL link instruction separately requires an RA clobber. Each real memory-touching callee requires `~{memory}`. The verdict does not compare expected clobber constants with themselves. Actual incoming/outgoing A0 is captured, and any input-only register must remain unwritten by that callee.

Independent SSA/raw checks also establish ordinary inputs and lifetimes: source is saved through a volatile private-frame access, freshly reloaded after erase, then passed as program A1; unlock/erase/program A0 comes from the original destination; status receives 49; lock receives the real program A0 and quarter returns real lock A0. Destination in S1 and CSR mask in S0 survive the five leaves, which do not write SP/GP/TP/S0/S1. Matching CSR operations use the same S0 mask around all five calls. Valid private frame, no adverse aliases and no asynchronous changes remain explicit premises.

Both languages retain eight GLOBAL FUNC/eight genuine code allocations totaling 394 bytes / 148 instructions: UND 0, RELA 10, global ABS 0. Unused status/quarter remain present; no stub, ABS provider, hidden provider or removed function. All new/old raw instruction fields agree with complete LLVM text, and every function and genuine provider relocation is reviewed. Write remains 72 bytes / 26 instructions with a 16-byte frame; timer remains 60 bytes / 23 instructions and frameless.

Complete IR comparison ignores only module/source filenames and scalar i64 srcloc source-position metadata. Beyond those, only the two A1 additions derived from old missing writes differ. Algorithms, types, attributes, effects, arguments and other declarations remain identical. The retained independent SSA checker also rechecks five real C write calls and twelve fresh volatile timer effects.

Each language rejects ten actual negatives. Eight emitted-IR mutations remove unlock A1, erase A1, status A5, program A6, call RA, program memory, or substitute wrong fresh-source/program-A0 origins. Two actual raw destination-field mutations make status newly write A4 and program newly write A7; unchanged declarations fail derived coverage. Mutants are decoded only in memory, never executed or written back.

Complete MD closure includes the owned overlay C, unchanged NV C/header, three old Flash files and stdint. Actual compiler/disassembler arguments, successful logs, complete archives, source/Python/tool/resource hashes are checked. Producer uses one fixed ordinary profile. Reviewer performs no duplicate compilation and does not borrow its verdict.

```sh
python3 check.py --project-root ROOT
python3 check.py --project-root ROOT --folder ROOT/experiments/tsl9-nv-write-call-contract/build/contract-v1/c --receipt NEW.json
python3 check.py --project-root ROOT --replay NEW.json
```

Read-only checks match 251 existing external dependency hashes and reader contexts in each of D/P. The new scope is not yet delivered; fresh native compilation in those copies is not claimed.

Default mode reads sealed metadata/reader dependencies without native objects. Explicit review reads new/baseline artifacts and writes a create-only receipt; replay rereads those artifacts without mutation. Python/POSIX sh source portability is not evidence of cross-OS native compilation or sh runtime execution. Actual LLVM evidence uses pinned Windows tools; denied Git Bash was not retried.

`compiler_call_contract_complete` is restricted to this actual ordinary-profile quarter calling these five genuine leaves with the reviewed ordinary input lifetimes. Existing timer A1/A2 exits, source slot/frame, scratch registers and fault-prefix differences remain. Full original ABI, fault/IRQ equivalence, physical placement, installed provider, hardware compatibility and flash success remain false/unproved. No CPU/ISA/ESIL/native/MMIO/HOST execution, network, hardware, linking or new BIN occurs in this review.
