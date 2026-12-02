# R41 independent service-initializer contract

The exact scope is Runtime V4.1.00 at12388..124D0:112 instructions/328 bytes, ending after RET124CE. BIN base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8, fresh read-only r2 decode and actual bytes agree for every selected instruction. static-evidence.json preserves the complete body, raw byte hash, five PC pairs and all17 fresh pointer-table calls.

This is static/compile-only evidence. No original or rebuilt target code is executed/emulated, and no network, BLE/CAN/UART/Flash/hardware operation or UID/VIN reading occurs. Callback-address candidates11844/112BE remain opaque; their bodies are not read. Identity chains19736/935C, protected dispatch13E6A, secrets13EFC/13F00 and callbacks87C4/85E2 are outside this scope. No callback/table data is copied or guessed.

## Frame and three address candidates

The function allocates48 stack bytes and saves s0 at40, s2 at32, ra at44, s1 at36 and s3 at28 in that actual instruction order. s0 becomes40000, used as the pointer-table base across calls. The function has no direct JAL to another function, conditional branch, loop or CSR operation: all17 calls are indirect JALR a5 with a fresh preceding LW of the relevant slot. Callee stack and s-register preservation remain external ABI requirements; no physical ROM mapping/prototype or memory effect is proved from these operands.

| AUIPC / ADDI sites | Destination | Original target | Role supported only by caller operands |
| --- | --- | --- | --- |
|12394 /12398|s2|2000BFD0|Address passed to zero-shaped call with length24|
|123AC /123B0|s1|2000BFE8|Address passed to zero-shaped call with length36|
|123C8 /123CC|a0|11844|Opaque callback-address candidate|
|12492 /12496|s1|2000BFC4|Address later passed to zero-shaped call with length12|
|124B4 /124B8|a0|112BE|Opaque callback-address candidate|

The three apparent RAM ranges are[2000BFD0,2000BFE8),[2000BFE8,2000C00C) and[2000BFC4,2000BFD0) if those length operands denote bytes. Their original adjacency does not prove ownership, complete structure definitions or a valid combined allocation. Keep three explicit layout obligations instead of allocating or merging arrays. The physical40048 operation and complete zeroing effects remain unknown.

For a relocated image each pair must prove an actual HI23 target, same-AUIPC LO24 anchor and original opcode/register fields. The two callback targets must stay explicit undefined identities; no empty callback bodies or fixed original numeric addresses should replace them.

## Exact sequence of17 calls

All addresses below are hexadecimal; parameter values are decimal unless prefixed.

| Call site | Fresh pointer slot | Explicit register preparation and following writes |
| --- | --- | --- |
|123A8|40048|a0=2000BFD0,a1=0,a2=24|
|123BC|40048|a0=2000BFE8,a1=0,a2=36|
|123D0|40080|a0=opaque11844; FFFE U16 written to first region+6 before call, returned low8 stored at first region+0|
|123E0|40154|a0=2,a1=80|
|123EA|40154|a0=7,a1=6|
|123F6|40154|a0=8,a1=160|
|12402|40154|a0=13,a1=100|
|12428|40168|a0=1039,a1=4,a2=sp+12|
|12436|40168|a0=1032,a1=1,a2=sp+8|
|12446|40168|a0=1033,a1=1,a2=sp+9|
|12456|40168|a0=1034,a1=1,a2=sp+10|
|12466|40168|a0=1037,a1=1,a2=sp+11|
|12488|400C4|No new argument-register setup; repeated RAM fields written first|
|1249A|400C8|a0 freshly LBU-read from first region+0; s1 rebound to2000BFC4 before call|
|124A4|40050|a0 freshly LBU-read again from first region+0,a1=1|
|124AE|40048|a0=2000BFC4,a1=0,a2=12|
|124BC|40080|a0=opaque112BE; returned low8 stored at2000BFC4+0|

Every pointer slot is freshly loaded for each invocation, including repeated40154/40168/40048/40080 operations. Do not reuse an old pointer or merge calls. Argument registers not explicitly prepared retain actual prior instruction/callee state, not invented zeros/defaults. The raw constants do not establish time units, service identifiers, structure types or successful configuration. No callee result is tested for failure or success by this body.

## Stack payload order and live storage

After the four40154 calls, the exact initialization sequence is:

1.12408 SB2 tosp+8.
2.1240E SB3 tosp+10.
3.12412 SW zero tosp+12..15.
4.12414 SB1 tosp+9.
5.12418 SB1 tosp+11.

The resulting initial bytes at8..11 are[2,1,3,1], but that final array does not replace the actual write order. The word at12..15 is initialized by one32-bit store, not four byte stores or a whole-frame clear. Other local bytes are not initialized by this body.

The five40168 calls share these actual stack objects. Parameter1039 receives length4 atsp+12; the remaining four receive length1 atsp+8/9/10/11. Do not clone them into detached immutable buffers, widen the byte payloads, reorder stores into ascending indices or assume prior callees cannot affect later live stack data. Synchronous pointer preparation is observed; physical callee read/write/retention behavior and prototypes remain unknown. No memset effect is assumed solely from zero-shaped arguments.

## RAM write order, prefix and rereads

After the first two40048 calls, the function loads the40080 pointer, sets s3=-2 and SH-writes low16 FFFE to2000BFD0+6 before invoking callback-address candidate11844. Only after that call returns does it SB returned a0 low8 to2000BFD0+0. Neither write implies a typed task/connection prototype; these are concrete register/width/offset facts.

After the five stack-parameter calls, it loads a5=-128 and SB-writes low8 value80 to offsets0,12 and24 of2000BFE8, in that order. It then freshly loads the400C4 pointer before SH-writing FFFE to offsets2,14 and26, in that order, and only then JALRs at12488. Thus all three byte writes precede all three halfword writes, with a live pointer-table load between the groups. A per-record SB/SH loop would alter the observable prefix. The12-byte stride is established by repeated offsets; a complete three-record structure/ABI is not.

The first task/handle byte at2000BFD0+0 is LBU-read separately at1248E and1249E. The400C8 call lies between them and may have unproven effects on shared memory, so the second read must not reuse the first value. Both reads also occur after400C4, so an early saved registration result is not a substitute.

The12492/12496 pair changes s1 to the secondary2000BFC4 address before the400C8 call. s1 is not an argument register; this preparation does not establish a new a1/a2 argument for that call. The new s1 is used later for the length12 zero-shaped call and final returned-byte store. Correct preservation of s1 across the intervening ROM calls remains a physical ABI obligation.

The final40080 call is made with callback-address candidate112BE, and its returned low8 is stored at secondary+0. The function then restores ra/s0/s1/s2/s3 and sp+48 and RETs. SB does not truncate the a0 register, so observed final a0 is the full raw final ROM result, not a synthesized success flag or stored byte.

If any opaque callee does not return, later stores/calls and epilogue do not occur; earlier explicit state and stack writes are not rolled back. There is no timeout, validation, retry, error-status branch or CSR masking in this body. Static agreement does not establish concurrency safety, callback execution, ROM effects, valid initialized state, physical service registration or BLE behavior.

## Native and platform boundary

The new source retains the actual service entry at stable asm name tsl9_runtime_unported_12388, five symbolic HI23/LO24 pairs, three explicit RAM-layout UND symbols and two explicit opaque callback UND symbols. Because there are no direct symbolic code calls within this scope, only the five address pairs need relocation normalization; all17 pointer loads/JALRs and all stack/RAM accesses remain unmasked and exact.

The parent also implements an RTC cohort and shared helper aliases in separate sources. Their semantics are outside this review. Later independent checks will freeze genuine RED/GREEN source snapshots, compile C/C++, inspect unit and full-platform ELF, prove the existing caller now binds to actual12388 and preserve prior function/vector bytes. They must not follow opaque callbacks, allocate the RAM state, invent a ROM ABI or supply a dummy final link. Original/rebuilt execution, physical hardware/ROM/core ABI, complete RAM ownership, version mismatch and flashable OTA packaging remain unverified.

## Independent native RED/GREEN

The parent combined the service initializer and RTC cohort in target_ble_services.c/.h. The full unit has15 functions/627 instructions/1930 bytes; its RTC semantics are another reviewer's scope. This review independently claims only the112-instruction/328-byte service entry and its five address pairs. The unit's overall counts are checked as metadata rather than silently included as independent behavior coverage.

RED was copied before the parent replaced the source. RED C/H and verifier were all preserved as native copies; their immutable parent red-snapshot counterparts and original RED-time model paths are recorded in snapshot-manifest.json. GREEN C/H/verifier are likewise native-copied after API readiness. There are four source/header copies and two verifier copies. Parent verifier SHA256 is359d192bf745744cf924089bad4d020dec5120a56eb0ec53a279c4de7caa6555 in both snapshots. This worker executes its own Python ELF verifier, not those archived parent scripts.

GREEN C SHA256 is af28f49385908118a7b3972994e75a3330ac228fcbbc69bee3bf33af4b649649; header SHA256 is8d6fc210fa642b4076f84893a6b5fe6e33dae679e3b7e095cf302a141469185f. native-bindings.json names the declared source API symbols for the five original target identities. It supplies linkage names only; original BIN bytes and raw PC calculations remain the behavior/address oracle.

The independent verifier compiles frozen inputs under Clang18 as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17, with warnings as errors and relaxation disabled. Only host compiler/verifier processes run. red-c.json, red-cpp.json, green-c.json and green-cpp.json retain exact flags, source/compiler/readelf/artifact hashes and results; execution-status.json retains actual process exits.

| Independent check | C | C++ |
| --- | --- | --- |
| Wrong-RET RED |1 scoped mismatch, actual exit1; actual body2 bytes|same|
| GREEN |328-byte service body and5 PC-pair proofs pass, actual exit0|same|
| Raw compiler object bytes |5704|5704|
| Raw object SHA256 |8682e7055d2ce12186869c0b396c3c58e6154db1087688d9bd845668045e31e7|same|

RED explicitly declared eight undefined names using assembler globals even though its fifteen fixture bodies were only RET. This is retained fixture metadata, not a false claim that those bodies contain the expected references. GREEN has2 global definitions,8 undefined dependencies and39 relocations, with zero allocated writable or non-executable data and no RELAX relocation. The parent's6612-byte artifact is a later ld-r unit, distinct from the5704-byte raw compiler objects.

For the independently reviewed service function, exactly ten relocations form five HI23/LO24 pairs. Each proves the correct declared undefined target, zero addend, same actual AUIPC anchor and original opcode/register fields. Only those40 bytes are normalized; the other288 bytes, including all17 ROM pointer loads/JALRs and every stack/RAM update/reread, match literally. The three RAM names are __tsl9_ble_service_state_24, __tsl9_ble_connections_36 and __tsl9_ble_service_state_12; the opaque callback names are tsl9_runtime_unported_11844 and tsl9_runtime_unported_112be. All remain undefined with no allocation, data initializer or callback stand-in. This establishes emitted instructions, not actual ROM effects or service initialization success.

## Independent full-platform preservation

platform-input preserves native copies of26 current C/header/verifier dependencies plus the two compact parent receipts. The original BIN is hash-guarded, not duplicated. platform-snapshot-manifest.json records all28 copies. audit_bindings.py independently parses the retained linked-relocatable ELF artifacts, actual symbols/sections/relocations and old R40 reference artifacts. It does not treat truncated parent stdout as retained proof and does not execute the copied parent verifier or target code.

| Platform artifact | C | C++ |
| --- | --- | --- |
| Bytes |36604|36724|
| SHA256 |36f86f5a1fbab2e5c55bf19a85efce463a413872f8b325ecd521cd054fe08011|2189dc99c70f7cf5691ac0554ec18af399da755ed00f1b94b99c895ed24ea23f|
| Global definitions |24 public and2 hidden|same|
| Undefined dependencies / relocations |37 /257|same|

Both platforms independently pass the same328-byte service/five-pair checks. The earlier8E82 caller's R17 at offset306 now resolves to the defined service12388, and its R17 at offset40 resolves to the defined RTC1986A. The latter is linkage metadata, not independent RTC semantic coverage. All three service RAM layouts and two opaque callback candidates remain UND. No writable allocation, RELAX relocation, additional readonly allocation or dummy body was introduced by this new unit.

All114 existing R40 function bodies match literally in the new platforms. The observed82-word vector block and all62 relocation target identities remain unchanged; this does not establish a physical IRQ count or final vector placement. All old allocated non-executable data, including the13 advertising bytes, is preserved with no new allocation.

For each language,11 old raw compiler objects are also compared independently. Nine complete object SHA256 values are unchanged. The two changed objects are exactly target_board_init and target_events: each retains all seven original function bodies, every existing relocation and its allocated non-executable data. Their new GLOBAL/HIDDEN aliases point to the same actual section, value and size as the existing18E96 and18FC6 bodies. These checks establish alias identity and preservation, not newly reviewed RCC/RTC semantics.

The remaining37 UND dependencies still prevent a final native image. These ET_REL bundles are compile/relocation evidence only: actual RAM ownership, ROM effects, callback execution and prototypes, physical core/interrupt ABI, final memory layout, OTA container and flashability remain unverified. This worker did not write the product, execute original/rebuilt code, emulate it, inspect forbidden identity/callback bodies or access network/hardware.

Final sealing occurs before the parent's separate R41 product copy, while the user product still has the recorded R40 manifest a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4. This seal describes frozen native producers and independent evidence at that phase. A later parent product delivery does not rewrite this receipt or become an action performed by this worker.
