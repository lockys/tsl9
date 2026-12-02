# Resident slot and literal parameter contracts

No read extent is closed by this review. The actual latest C/C++ objects preserve all original 23 UND and the eight new literal UND as GLOBAL NOTYPE0, size zero, default visibility. The baseline is `data-anchor-extension-ecb8f64d6d3640f2b8d2d6f6f6ad776e`, receipt SHA256 `df90a9590431a62c937231117675a308feac9887a9aebce5825ee9bc76d86c09`: 614 allocations, 7,238 RELA, 31 UND. No provider or data carrier is generated.

The 17 address consumers occupy 16 callsites in the original 912-instruction [119C8,12506) graph. Fifteen callsites have nominal slot 4003C. The remaining callsite, 12382, passes two pointers through a1 and a2 to slot 401B0. They must not be treated as two length-based reads. The saved SDK header is V1.40; its default function table is 40034, so JT(2)=4003C, JT(6)=4004C and JT(95)=401B0.

At header line 2773, JT(2) is **tmos_memcmp**, declared `BOOL(src1,src2,uint32_t len)` with TRUE meaning same and FALSE meaning different. BOOL is unsigned char at line 33. This is not the libc memcmp zero-equals convention. Copy is the separate JT(6) interface at line 2777. At line 4659, JT(95) is the candidate `GAPRole_CentralStartDevice(uint8_t taskid,pCB,pAppCallbacks)` interface. These are saved candidate declarations; they are not original target ABI proofs. The original Runtime has the V1.3 marker, while the saved header says V1.40 / V1.4. The saved table snapshot comes from a separate fixed 64be955... candidate revision. Matching numeric slot positions do not identify the original resident or combine these versions into one proven ABI.

The saved candidate table's 4003C word is 20000442, in low RAM outside the saved ROM-byte region catalog. The candidate body at that point is unavailable in the inspected saved sources. Actual target slot words, low-RAM function contents, resident dispatch behavior and callee-preservation rules are unavailable. Even a candidate body cannot be substituted for the missing original one.

The following table records caller register facts, not asserted C parameters. `Z→` and `NZ→` mean the immediate actual zero/nonzero branch on returned a0. Under the saved candidate comparison declaration only, zero would mean different and nonzero same. No literal payload is printed.

| Call PC | Literal address / pointer register | Caller a2 | Nominal slot | First return-a0 use |
|---|---|---:|---|---|
| 11AA6 | 1A5B0 / a0; a1←s5 | 7 | 4003C | NZ→123C4 |
| 11ABC | 1A5B8 / a0; a1←s5 | 19 | 4003C | Z→11BFE |
| 11C0E | 1A5CC / a0; a1←s5 | 5 | 4003C | Z→11CC8 |
| 11CD8 | 1A5D4 / a0; a1←s5 | 11 | 4003C | Z→11D26 |
| 11D36 | 1A5E0 / a0; a1←s5 | 5 | 4003C | NZ→11CDC |
| 11D4A | 1A5E8 / a0; a1←s5 | 4 | 4003C | NZ→11CDC |
| 11D5E | 1A5F0 / a0; a1←s5 | 13 | 4003C | NZ→11CDC |
| 11D76 | 1A600 / a0; a1←s5 | 6 | 4003C | Z→11EE4 |
| 11EF4 | 1A608 / a0; a1←s5 | 8 | 4003C | Z→11FD8 |
| 11FE8 | 1A614 / a0; a1←s5 | 6 | 4003C | Z→120AA |
| 1205E | a0←s3; a1=1A638+6*(2*i+u8) | 6 | 4003C | Z→1209C |
| 120BA | 1A61C / a0; a1←s5 | 10 | 4003C | Z→12114 |
| 12124 | 1A628 / a0; a1←s5 | 2 | 4003C | NZ→120BE |
| 12138 | 1A62C / a0; a1←s5 | 9 | 4003C | Z→1240C |
| 12382 | 1A668 / a1, 1A674 / a2; a0 from entry | pointer 1A674 | 401B0 | Not locally read; overwritten at 12444 |
| 123BE | 1A5A8 / a0; a1←s5 | 4 | 4003C | Z→11A96 |

`literal-abi.json` contains all a0..a7 register queries and the a5 call-target query in two finite def-use analyses, with a 388-node source-expression DAG. The strict analysis makes all register effects of any unproved call unknown. The nominal analysis explicitly assumes s0..s11/sp/gp/tp survive calls, while a0..a7 and temporaries remain unknown afterwards. It lists the intervening calls on which saved-base slot propagation depends; those are assumptions, not a recovered ABI. Loops yield conservative dependency cycles instead of being executed or unrolled. Branch feasibility, arbitrary interior entry, aliases and concurrent mutation are not closed.

Fresh local base/load/call sequences independently establish numeric slot addresses on their shown paths: 11D62/11D66/11D76 gives 4003C; 12040/12056/1205E gives 4003C on the first shown loop path; 1236A/1236E/12382 gives 401B0. No intervening call occurs in those local slices. The slot contents remain unknown. The other saved-base propagations, and later iterations of 1205E, need the explicit preservation assumption. The actual latest 614-allocation scan finds no captured external direct/linear/return-continuation or relative-table edge into this graph; the only HI entry materialization is the original canonical 119C8 reference at 12546. Arbitrary indirect incoming remains unknown.

For 1A638, the original 12046 LBU samples an unrestricted u8 before the later zero store. The first local iteration fixes i=0 and forms 256 possible pointer values `1A638+6*u8`; the broad four-iteration domain, conditional on preserved saved registers and the shown loop, has 262 distinct pointer values `1A638+6*(2*i+u8)`, i=0..3. This closes only a syntactic pointer-value bound, not a callee read domain. It does not prove that any particular sample occurs on the device.

Even **if** the original slot implemented the saved candidate comparison signature and read six bytes, the first iteration's maximum pointer is 1AC32, giving end 1AC38: 56 bytes beyond the captured image end 1AC00. The conditional four-iteration maximum end is 1AC5C, 92 bytes beyond it. These are explicit candidate-contract calculations, not observed target accesses or proof of a runtime bug. They rule out justifying a six-byte carrier or assuming a small first counter from the shown code. No missing source bytes are synthesized or borrowed.

Nine literal address points already lie in the old 191-byte carrier [1A547,1A606). That storage fact does not establish these new opaque callee read extents. The eight absent literal bases remain UND. The two 401B0 pointers may have a different candidate role, but their original object type, size, callback fields and lifetime remain unknown. Closing any of these contracts needs original resident/table/low-RAM evidence or an independently justified matching interface and input/read-domain proof.

Recompute with `python inspect-literal-abi.py --check`. This reads local pinned inputs, checks both actual ELF modes and all 17 HI/own-LOW references, rechecks all 912 original instructions with r2, derives the finite def-use DAG, register/return contracts and pointer bounds, validates saved SDK/table evidence, and compares the deterministic JSON without writing. Without `--check` it updates only its own unsealed report. This scope performs no target execution, emulation, network, hardware, firmware build, BIN production, ROOT/D modification or tool installation.
