# R52 independent complete dispatcher flow

## Source and complete boundary

Deep scope is only mode8294..829E (3 instructions/10B) and dispatcher14AF8..1524E (654 instructions/1878B), all right ends excluded. Fixed server Runtime V4.1.00/base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. static-evidence.json independently matches every657 instruction's raw bytes/width/opcode/type against fresh bounded r2, canonical and retained candidate. No callee body is inspected.

Exactly two data ranges are newly read:1A33C..1A358/28B and1A358..1A378/32B. They are relative branch tables and all15 ordinal destinations are actual instruction boundaries inside14AF8. No neighboring byte, opaque1A334, initialized data, callback or lookup content is read. Whole-input streaming digests only establish identity.

## Mode, entry and return contract

Mode performs AUIPC/LBU at8294/8298, reading original2000BFB1 and returning the raw zero-extended byte if the load completes. Existing __tsl9_state_bfb4 with HI addend-3 carries that address; LO12_I references its actual AUIPC anchor. There is no allocated new base or inferred struct.

Dispatcher frame16 saves s0+8 and RA+12, snapshots input a0 in s0=P, then calls mode. Unsigned BLTU at14B06 rejects modes>6. That path restores frame, sets a0=0 and tails105C8; it is not a local return0 and the downstream result/effect is unknown.

For0..6 it shifts a0 by2 and adds the first table's address. Therefore a0 becomes the actual table-entry address, not the original mode or input pointer. It loads the signed-relative word, adds the same table base and JR to a case. Table destinations in ordinal order:
0→14B1C;1→14B28;2→15162;3→15182;4→151A2;5→151E2;6→15222.

Mode0 restores the frame and tails109DC(P). Mode1 uses LHU[P+0] and a balanced comparison tree with unsigned splits, followed by case-specific field predicates. Modes2/3 route ID169 to106EC, and ID540 to10754/107C0 respectively. Mode4 routes169→106EC,393→10840,1676→1087C. Mode5 routes890→10942,929→10892,1002→10986. Mode6 routes169→106EC,1176→107B2. These are numeric dispatch relations, not identified vehicle effects. Unmatched paths join14B6C.

Common14B6C restores RA/s0/SP and RET without assigning a0. It preserves the live scalar produced so far. For paths with no intervening a0 assignment/call it is the first table-entry address (old base1A33C plus4*mode). Some call-gated paths return raw a0=0 on a tested zero result. Tail paths inherit downstream behavior. Do not normalize a0 to bool/mode/zero. Case15070→1835A deliberately has no input-pointer move, so it receives live a0; inserting a0=P would change the original caller operands. Absolute incidental table-pointer values also depend on final placement: relocatable controlflow proof does not prove the original numeric pointer without a final image map.

## Full external edge and CFG ledger

All79 external direct edges are four-byte JAL:21 rd1 calls and58 rd0 tails, to69 distinct addresses. One target is newly defined private8294, one is the existing C544 body shared by alias, and67 are unreconstructed direct-address dependencies. external_edges in static evidence preserves every exact site/target/rd. Calls have continuation only if the opaque callee returns; tail/RET behavior is not invented.

All conditional branch and compressed-jump targets were independently decoded from raw immediates and checked against r2. The complete body partitions into211 basic blocks. All211 are reachable in a conservative structural graph allowing either branch and a return from each call. This is a graph property, not observed execution or proof any physical state reaches a route. Internal target/ordinal order and duplicate entries are retained.

There is no input-length/null/span validation in this body. It reads halfwords/bytes directly at P+0,+3,+4,+5,+8. The frame does not copy or sanitize input. Earlier opaque calls and aliases can affect later reads; saved-register/stack assumptions are ABI obligations, not physical proof. Numerous mode1 routes pass (a0=0,a1=0..18,a2=P) to829E before a later tail or as the tail itself; raw arguments/order and all intermediate return tests are preserved. No operation inside829E or any other dependency is inferred.

## Local GP state, widths and order

The only GP accesses are the eleven sites listed in static evidence. They are byte loads/stores, not widened words and not inferred hardware flags. In mode1's ID2047 branch, P+3 is compared with exact1/2/3; other values return through the common epilogue.

ForP3=1, write GP+348 = unsigned((P8 &7)<4), then freshly read P4 and write GP+355=(P4>>3)&1. ForP3=2, write GP+353=((P8 &0x18)==8). No “successful state update” or vehicle meaning follows. Preserve store/read order when P may alias GP data.

ForP3=3, second-table ordinal is (LBU[P5]>>2)&7. It maps:
-0→15114: byte GP356=7.
-1→1511C: GP356=8.
-2→15120: fresh GP354 nonzero gives5; otherwise fresh GP348 or then GP352 nonzero gives1; otherwise3.
-3→1513C: fresh GP354 nonzero gives6; otherwise fresh GP348 or then GP352 nonzero gives2; otherwise4.
-4,5,6→the same1515C target: GP356=0.
-7→15158: GP356=9.

The repeated4/5/6 destinations are intentional original table ordinals. No initial GP value is assumed; this body does not write GP352 orGP354. All accesses and short-circuit reads remain literal. The ordinal expressions bound table indices algebraically; input pointer validity and physical effects remain unknown.

## Role-unknown1051C address and native obligations

Three pairs14F46/14FFC/1509C form address1051C as a0 for106B8 with a1=P. Two sites call106B8 and branch on its raw return; the third tails it after an earlier call. The address is an opaque carrier only. It is not established as callback/function/table, no body or contents are inspected, and an extern byte-array declaration conveys no object type/extent/allocation proof.

There are six genuine HI23/LO24_I pairs: mode data with addend-3; two defined table bases; three opaque1051C address references. Root external79 JAL relocations preserve rd1 versus rd0. Before accepting native tables, actual compiler ADD/SUB relocation types, case-symbol offsets, actual base and ordinal must be checked against the original15 destinations; the other worker owns deep table-expression validation. Root C544 must resolve one strong hidden alias of the old206-byte TX body, never a duplicate implementation.

Expected native progress adds two bodies and60B readonly table data while keeping all old229 physical/244 FUNC names,15 aliases,RO353 and vector82/62 unchanged. Actual native/unit/platform receipts must establish the counts and bindings; increased explicit UND are dependencies, not working downstream features.

## Safety and remaining gaps

Offline static analysis/host checkers/crosscompilation only. No original or reconstructed target execution/emulation, network or hardware/BLE/CAN/UART/SPI/Flash. No downstream/protected bodies, opaque contents or vehicle-effect assertions. V4.1.60 equivalence, MCU/PCB/RAM/ROM/GP/IRQ/stack, final placement/image/OTA acceptance and full replacement versus hybrid remain unresolved.

## Actual native checks

The independent corrected RED builds compile in both languages, then fail for the RET-only root and all15 missing table expressions; the real10-byte mode reader passes. Correct GREEN builds match every unmasked instruction byte, all79 R_RISCV_JAL edges including the local mode call, six exact HI23/LO24 pairs and15 ordinal bindings. The normalization covers364 relocation bytes; all1524 other code bytes, including register/width/internal branch/epilogue operations, remain literal.

The actual emitted table expression schema is ADD32(type35) case minus SUB32(type39) actual table base. All15 ordinal destinations and duplicate state ordinals match the original. This worker independently checks binding/bytes; the peer owns deeper table-expression review.

Raw dispatcher components are8328B SHA4b14fecf2682fb2eb356c42128cc99f2286ff4787868bc3492eb99fe42abfb40 in both languages. Independently linking each with ld.lld -r --no-relax produces8608B SHAa492b7a45e977628311a1dddd035a12d756e194b137a7892793ebcc9c86d2139, exactly the parent unit artifact. The earlier size difference is a verified component-versus-linked ELF container distinction. Neither is a final firmware image.

Both independently compiled22-object platforms exactly match the parent: C83692B SHA7ea6c3dabdf9e35ed9cf822013749217458703031fda45d8c6c0ca24b960846a; C++83812B SHA9e125db7a6ad0f24b46a6ff5d6b628ee42bff0e950d877413ec863eec3caf526. They retain all229 old physical bodies/244 old FUNC names and15 old hidden aliases literally; new totals231physical/247names,42public+16hidden,121UND/736relocations. Of21 old component objects,20 are SHA-identical; TX changes only to add the strong-hidden206B same-body alias. All37 TX relocations,17 old physical bodies/23 old names, six previous aliases and data survive the genuine missing-alias RED/GREEN sequence.

The original353B readonly data,82 vector words/62 vector relocations, IRQ/reset/MEPC bodies and old caller arguments/order are preserved. The old dispatcher caller now resolves to the actual defined root. The new60B are the two identified branch tables only.

Eight finite authored ELF mutations are rejected: missing local-mode JAL relocation, wrong mode addend, wrong LO anchor, opaque address rebound as data, rd0 changed to rd1, changed common epilogue bytes, altered mode-table destination and altered duplicated-state ordinal. These are host checker tests, not execution or simulation of a firmware path.

## Seal phase and limits

The final audit must read actual R52 product295files/212inputs and manifest5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125. Static and original native producers remain historically bound to the R51 290/209 manifest89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50 via exact prior-product evidence. At seal, the root verification still describes R51 until analysis copy; destination R52 checks are read and labeled separately.

No downstream behavior, input-pointer validity, saved-register ABI, physical GP/RAM/ROM mapping, numeric incidental table-pointer equality after relocation, V4.1.60 equivalence, final link/image or OTA/device success is established. In particular,1051C remains an opaque address operand only;67 newly exposed dependencies remain unresolved. No target code was executed or emulated.


