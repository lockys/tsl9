# R40 independent BLE initialization contract

This is a bounded offline fixed Runtime V4.1.00 audit. BIN base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8, fresh read-only r2 decoding and raw bytes agree. static-evidence.json retains all selected instruction bytes, seven PC-relative address pairs, six direct calls, twenty indirect call sites and the exact13-byte readonly payload. Original gp20004000 evidence is reused from the guarded R38 independent-gpio/static-evidence.json, tied to the same fixed BIN; it is not guessed from the new source.

No original or authored target function is executed/emulated, and no BLE/network/hardware/peripheral operation, installation or identifier reading occurs. The bodies19736,1986A,12388,173BC,87C4 and85E2 remain opaque and are not traversed. In particular19736's UID-related downstream,935C's identity chain,13E6A and secret13EFC/13F00 are outside this analysis. The opaque service-table bytes at19A94 are not read.

## Exact scope

| Function | Half-open range | Instructions | Bytes |
| --- | --- | ---: | ---: |
| BLE initialization |8E82..8FE6|117|356|
| Parameter773 byte wrapper |85C0..85E2|12|34|

Total:129 instructions/390 bytes, plus exactly13 separately counted readonly bytes at19A84..19A91. The scheduler/event functions9058/8FF8 are another reviewer's semantic scope. No unknown callback body or guessed callback-table extent is included in these counts.

## Frames, call ordering and live ROM pointers

8E82 allocates48 stack bytes and saves s0 at40, ra at44, s1 at36, s2 at32 and s3 at28. It establishes s0=40000 as the pointer-table base. The body makes nineteen JALRs, each after a fresh LW of its pointer-table slot;85C0 makes one more fresh-slot JALR. These are caller-operand contracts, not proof of a physical resident library, exact C prototype, side effects, register preservation or successful initialization.

The first call at8EA4 uses the pointer loaded from40048 with a0=2000B18C, a1=0 and a2=2124(84C). The original state range implied by a copy/zero-shaped length would be[2000B18C,2000B9D8), but the physical callee's zeroing effect and ownership of that memory are unproven. A new image must retain an explicit __tsl9_ble_state layout obligation; a dummy zero array does not establish compatibility.

It then calls19736 at8EA6,1986A at8EAA and9058 at8EAE, without independently proving their effects. The9058 call is a true2-byte C.JAL; the other five direct calls in this scope are4-byte JALs. Direct calls85C0,12388 and173BC occur later as described below. Unknown callees are explicit dependencies, with no empty stand-ins or identity-data inspection.

The remaining indirect call order and explicit operand preparation is:

| Site | Fresh pointer slot | Explicitly prepared operands / immediate aftermath |
| --- | --- | --- |
|8EBC|401A0|No new argument-register setup; s2=gp+165 and s1=gp+156 established before the call|
|8EC4|401AC|No new argument setup; s3=-2 established before the call|
|8ECA|401C0|No new argument setup|
|8ED8|40080|a0=opaque callback87C4; returned a0 low8 is stored atgp+165|
|8F04|40174|a0=774,a1=13,a2=readonly13-byte payload|
|8F12|40174|a0=785,a1=2,a2=sp+12|
|8F22|40174|a0=786,a1=2,a2=sp+14|
|8F2E|40154|a0=3,a1=160|
|8F3A|40154|a0=4,a1=160|
|8F4E|40168|a0=1024,a1=1,a2=sp+14 after one-byte zero write|
|8F54|400C4|No new argument setup|
|8F62|40080|a0=opaque callback87C4; returned low8 stored atgp+156|
|8F78|40080|a0=opaque callback87C4; FFFE U16 written atgp+158 before call, returned low8 stored atgp+160|
|8F8E|40138|a0=65535,a1=gp+136; FFFE U16 written atgp+162 before call|
|8FA4|40130|a0=gp,a1=4,a2=16,a3=opaque19A94 pointer|
|8FB2|40050|a0 freshly LBU-loaded fromgp+165,a1=8; s1 changed togp+152 before call|
|8FC4|40048|After unknown12388/173BC calls: a0=gp+152,a1=0,a2=3|
|8FD2|40080|a0=opaque callback85E2; returned low8 stored atgp+152|

Addresses in the table are hexadecimal (for example40174 means00040174). Any argument register not explicitly prepared retains actual previous instruction/callee state, not an invented zero/default. Literal values160,65535,4,16 and8 are not converted into units, structure sizes or callback prototypes without separate evidence.

All pointer-table LW operations remain live and ordered. Do not cache one function pointer for repeated calls, replace all ROM operations with host library functions as evidence, or infer every callee effect from the argument shape. The direct12388 and173BC calls occur after8FB2 and before the final40048/40080 pair; neither is followed into its body.

## Stack-buffer widths and aliasing

The main writes U16 value6 atsp+12 and U16 value1000 atsp+14 before calling85C0 with a0=1. It later passes those same live addresses separately to parameter calls785 and786 with length2. It does not clone them into unrelated detached buffers. At8F3C it writes **only U8 zero atsp+14** before the length1 parameter1024 call. That store does not clearsp+15; from the preceding explicit1000 store its high byte was03, subject to actual intervening callee effects. A guessed SH0 or whole-buffer initialization would change the instruction-visible state.

Only listed stack locations and saved registers are initialized. Other frame bytes are not assigned a fabricated known value. Physical library writes/retained pointers are not assumed from length-shaped operands, and the body supplies no pointer-lifetime guarantee beyond synchronous call preparation.

85C0 allocates its own32-byte frame, SB-writes incoming a0 low8 to its offset15, freshly LW-loads a pointer from40174, saves ra at28 and calls it at85DA with a0=773,a1=1,a2=its sp+15. It restores ra/sp and RETs without changing the ROM-returned a0. The payload is one actual byte; it is neither U16 nor a32-bit scalar argument. Its stack offset15 belongs to this nested frame, not the main's offset15. Native code must use the actual stack object/address rather than fabricate a logical SP or silently merge these frames.

## Live RAM writes and rereads

With original gp20004000, the written task/handle bytes aregp+165(200040A5),gp+156(2000409C),gp+160(200040A0) andgp+152(20004098). Only low8 returned bits are stored; the full a0 register itself is not truncated by SB. The FFFE halfwords atgp+158 andgp+162 are written before their corresponding indirect calls return, so prefix effects remain if those calls do not return. Do not move the writes after the calls or invent rollback.

The task byte used by8FB2 is freshly read at8FA8 fromgp+165, after multiple ROM calls and service setup. It may differ from the earlier8ED8 return or stored byte. Reusing an entry-time result/cached task identifier would discard this actual RAM reread. The final40048 call's a0=gp+152/a1=0/a2=3 is only zero-shaped preparation; its physical effects are unknown. The final registration's returned byte is then stored togp+152 regardless of the unverified high-level role.

After the last SB, main restores ra/s0/s1/s2/s3 andsp+48 and RETs. Its observed a0 remains the full raw scalar from the final ROM call, not a synthesized success status or the low8 stored byte. The wrapper similarly preserves its own raw ROM result. Actual callee register/stack preservation remains an external ABI obligation.

## Seven address pairs and readonly data

| AUIPC / ADDI sites | Original target | Required new-image treatment |
| --- | --- | --- |
|8E9C /8EA0|2000B18C|Explicit undefined __tsl9_ble_state|
|8ED0 /8ED4|87C4|Explicit unknown callback symbol|
|8EF6 /8EFA|19A84|Actual readonly13-byte object|
|8F5A /8F5E|87C4|Same unknown callback symbol|
|8F6C /8F70|87C4|Same unknown callback symbol|
|8F94 /8F98|19A94|Explicit undefined __tsl9_ble_service_callbacks|
|8FCA /8FCE|85E2|Explicit unknown callback symbol|

Each relocated pair must separately prove its HI23 target, LO24 same-AUIPC anchor and retained opcode/destination register. Keeping old numeric PC-dependent immediates or only masking their bytes would not establish a correct new target. The three87C4 preparations must refer to one stable opaque callback identity; they are not three fabricated implementations.

The only read static payload is exactly13 bytes, hex0201060302f0ff050954534c39, from19A84 through19A90 inclusive. It may be reconstructed as a true const13-byte object with matching native bytes. No bytes at19A91..19A93 or19A94 are copied or inferred as padding/adjacent content.

The19A94 operand is opaque. The literals a1=4 and a2=16 in its caller do not prove a16-byte table,64-byte table, element count, ABI or readable extent. __tsl9_ble_service_callbacks remains an undefined layout dependency with no dummy initializer, guessed function pointers or out-of-bounds16-byte copy. Nothing in this review establishes physical advertising, service discovery, task registration, connection state or successful BLE operation.

## Native-check boundary

The parent's unit also includes scheduler/event9058/8FF8 under another independent scope. This review freezes actual RED/GREEN sources, compiles only, proves both scoped bodies and their direct-call/PC-relative fields, verifies the actual readonly13-byte object, and inspects the stable caller binding and prior110 function/vector preservation in integrated ET_REL artifacts. Unknown direct/callback symbols and both new layout symbols remain explicit; no dummy implementation or final executable image is supplied.

ROM identity/prototypes, actual callback/data-table ABI and extent, shared SRAM/GP ownership, complete initialization, core/IRQ behavior, version mismatch, physical BLE/board behavior, OTA packaging and a flashable complete BIN remain unresolved. No native compilation/relocation agreement is represented as runtime or hardware evidence.

## Independent native RED/GREEN

Exact native RED and GREEN copies of target_ble_platform.c/.h are retained under red-input/src and green-input/src; snapshot-manifest.json verifies original/copy SHA256 equality. GREEN source SHA256 is d4f22f1830a6337a3910c893ae8f90b72d0a27ec5434fd6ff003518686cccae8; header SHA256 is4c049781354940a9c7a6bd3e9fdf229a3ac6aca352efbdcabf06889933b7c38d. The actual source preserves readable native instructions, live ROM/GP accesses, stack widths, explicit unknown symbols and a real const13-byte object. Review requested no source change.

The independent verifier compiles copied source as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17 under Clang18 with warnings as errors and relaxation disabled. Only compiler/verifier processes run; no target function or ROM/BLE operation executes. red-c.json, red-cpp.json, green-c.json and green-cpp.json retain flags and exact source/compiler/readelf/artifact identities; execution-status.json preserves actual verifier exits.

| Independent check | C | C++ |
| --- | --- | --- |
| Deliberately wrong MRET RED |2 scoped mismatches, actual exit1; const13 remains correct|same|
| GREEN |2/2 bodies,6 flow proofs,7 PC-pair proofs and const13 pass, exit0|same|
| Raw compiler object bytes |3048|3048|
| Raw object SHA256 |aefe02cf17d6cb85bd5ed31d6a72b0bd30678b172c17879918720356df20932e|same|

The34-byte parameter wrapper is literal-byte exact, including its actual stack-byte pointer and unmodified ROM result. The356-byte main is relocation-aware: only six direct-flow fields and seven8-byte address pairs are normalized. Each type17/type45 call is separately checked for exact site/width, RA-link encoding, correct symbol and actual defined/undefined state. Each HI23/LO24 pair proves target identity, same-AUIPC anchor and original opcode/register operands. All indirect calls, fresh pointer/RAM reads, stores, widths, immediates, frame and register operations remain unmasked and exact.

The readonly object is actual STT_OBJECT size13 in an allocated nonwritable section, with exactly the original13 bytes and no relocations within it. Standalone allocated non-executable data totals13 bytes, excluding any fabricated adjacent service-table content. The actual data SHA256 is20fd1ebc1f9da3a9f125d135fc9ef905c97f081e93b9e8dc40af30724c327a40.

The shared native unit's metadata is1 public definition,9 explicit undefined dependencies and26 relocations, with no allocated writable section or RELAX relocation. Scheduler/event semantics are another reviewer's scope; this does not independently claim all186 instructions/540 bytes. The parent's3468-byte artifact is a later ld-r unit, distinct from these3048-byte raw compiler objects.

## Independent integrated-platform proof

audit_bindings.py parsed complete parent receipts and actual eleven-component ET_REL objects, independently repeated the scoped body/call/pair/data checks and compared prior R39 artifacts. platform-bindings.json retains the evidence:

| Platform | Bytes | SHA256 |
| --- | ---: | --- |
| C |30860|62ed0d99625f574ecbf3f0d5d0858bd49502abb7e1d3684ce778c616cb158000|
| C++ |30980|2f4f0dadb9545095defea3a41c54d2bc009fb9ea5fc01732daa67e53e606205d|

Both have22 public definitions,33 unresolved dependencies and218 relocations. The unresolved set is12 explicit layout symbols plus21 actual unported function names. The six newly referenced opaque direct/callback functions and two new BLE layout symbols are still undefined, with no dummy body/storage or service-table copy. There is no allocated writable section or RELAX relocation.

The existing initializer tsl9_entry_init_922e+24 retains its true2-byte C.JAL type45/RA-link encoding to stable tsl9_runtime_unported_8e82, now an actual defined356-byte function. The old caller's emitted bytes are unchanged. All110 prior R39 function bodies remain literal-byte identical in both languages, as do the observed82-word vector section's data bytes and62 relocation target identities.

All prior allocated non-executable data sections are preserved. The only added such section is the verified13-byte readonly object, with no data relocations; no16-byte/64-byte service-table stand-in is present. Source/tool/artifact hashes agree before and after the audit. These results close the native symbol binding and preserve the existing artifact without proving physical BLE operation, table extent, initialization success or a flashable final image.
