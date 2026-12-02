# R42 independent RF initializer, task and status contract

This review covers only Runtime173BC..1743A,1724A..172C2 and172C2..1730E:44+43+22 instructions,126+120+76=322 bytes. It does not inspect17176 or170xx. Peer completion/retry/producer semantics are outside this independent review; their API/specification records are unit metadata only. The fixed server Runtime is V4.1.00, SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, loaded at8000. It is not the screenshot's V4.1.60.

static-evidence.json retains all109 bounded fresh r2 records and exact raw bytes, independently matched to the fixed canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. audit_static.py checks every byte, instruction boundary, seven PC-relative pairs, eight fresh ROM pointer calls and three direct edges. It runs only host analysis tools. No original/rebuilt execution, emulation, network or hardware operation occurs.

## Original address references and native relocation obligations

All observed RF RAM references in this scope share original base2000C79C. Preserve one explicit __tsl9_rf_state undefined layout symbol with exact addends. A zero-shaped initialization call with length268 does not prove complete allocation, ownership, RAM safety or a general structure definition.

| AUIPC / consumer | Original target | Operation / addend |
| --- | --- | --- |
|173C8 /173CC|2000C79C|ADDI, base+0|
|173E0 /173E4|1724A|ADDI, actual task callback candidate|
|17418 /1741C|172C2|ADDI, actual RF status callback candidate|
|17296 /1729A|2000C7A5|LBU, base+9|
|1729E /172A2|2000C7A6|ADDI, base+10|
|172EA /172EE|2000C7A6|LBU, base+10|
|172FA /172FE|2000C7A7|LBU, base+11|

These seven pairs are all I-form consumers, requiring HI23/LO12_I24 pairs anchored to the actual AUIPC and retaining original registers/opcodes. There is no S-form pair in this independent scope; unit-wide S-form operations belong to the peer's scope. Do not carry original PC-dependent immediates into a relocated image.

The task has one32-bit JAL ra at172B8 to171C2. Status has32-bit JAL x0 tails at172D8 to17216 and17308 to171C2. rd and tail behavior must remain exact; the targets' bodies/meaning are outside this independent review. No additional target/caller or physical ABI is inferred.

## Initializer173BC..1743A

The function allocates48 stack bytes. It stores s0 at+40, s1 at+36 and ra at+44 in actual instruction order, assigns s0=40000 and s1=RF base, and restores ra/s0/s1 followed by sp+48 and RET. The32-byte descriptor occupies current sp+0..31; saved registers begin above it. No native fake-stack address or dummy RF RAM allocation is needed.

| Pointer LW / JALR | Table address | Prepared arguments |
| --- | --- | --- |
|173C4 /173DA|40048|a0=RF base,a1=0,a2=268|
|173DC /173E8|40080|a0=1724A callback candidate|
|173EE /173F8|40048|a0=current sp,a1=0,a2=32|
|17428 /1742E|401C4|a0=current sp|

Each pointer is freshly LW-loaded before its own call, including the two40048 calls; do not cache or merge them. The returned low8 from40080 is SB-stored to RF base+0 at173EA, before the second40048 pointer load. There is no error/FF check. The first opaque call's effects, registration result validity and task execution are not established by these operands alone.

After the32-byte zero-shaped call, exact explicit stores are SW0x8E89BED6 atsp+8, SW0x00555555 atsp+12, SH0x2501 atsp+0, SW172C2 atsp+16 and SB4 atsp+25, in that order. The halfword store writes little-endian bytes[1,37] together. Do not replace it with two byte stores, reorder fields, clear the whole frame, initialize saved registers as descriptor data or snapshot an unrelated32-byte object. Bytes not explicitly written here depend on the40048 callee contract. The descriptor is passed through its actual live stack address.

The retained R9 official-header/config-layout/contracts identify a naturally aligned RV32 rfConfig_t of32 bytes and pfnRFStatusCB_t as void(uint8_t sta,uint8_t rsr,uint8_t *rxBuf). Conditional on the declared ROM binding and memset effect, the values correspond to LLEMode1,Channel37,Frequency0,accessAddress0x8E89BED6,CRCInit0x00555555,rfStatusCB172C2,HeartPeriod4. These are supplied configuration values, not measured RF behavior. Header field naming, defaults or comments do not prove the actual resident ROM/table/version, descriptor retention/lifetime, radio settings applied or callback execution. The function does not inspect RF_Config's result: final raw a0 remains that callee's full returned scalar through the epilogue.

## Task1724A..172C2, including all post-RET tails

The16-byte frame saves s0 at+8,ra at+12 and s1 at+4. s0 retains the full raw32 incoming a1. The entry computes signed signextend16(a1) only for its branch, so bit15 gives the first path priority; it does not truncate the saved events or later XOR result to16 bits. Do not stop disassembly at the first RET17278: the two additional paths at1727A..172C2 branch back to the same epilogue17270.

1. If bit15 is set, s1 becomes40000 and pointer4006C is freshly read at17262 then called at17264 with the original incoming a0 still present. If returned a0 is nonzero, pointer40068 is freshly read at17268 and called at1726A with that actual returned pointer in a0. There is one receive and at most one deallocate call, no message-draining loop and no message payload inspection. Return a0 is raw32 events XOR0x8000.
2. Otherwise, if bit0 is set, fresh pointer401D0 is read/called at17284/17288. After it returns, fresh pointer401CC is read at1728A before any payload load. Then a3=255,a2=255, a1=LBU RF base+9 at1729A, and a0=RF base+10. JALR172A6 uses that earlier fresh401CC pointer. Length is the live byte; there is no local payload clamp, buffer bound, status check, retry or copy. Return a0 is raw32 events XOR1.
3. Otherwise, if bit1 is set, a0=1 precedes direct JAL ra to171C2 at172B8. Only after return does a0 become raw32 events XOR2. That callee's body/effects remain the peer's scope.
4. If none of the recognized bits is set, a0=0 and the shared epilogue returns. High/unrecognized event bits alone are not passed back as residual events.

The priorities are therefore bit15,bit0,bit1. The original full-width shifts/XORs and all saved-register/ROM side effects are part of the emitted contract even when a declared scheduler prototype would normally narrow events. The table pointers and RF length/payload remain live in original load order; hardware success or scheduling is unverified.

## Status172C2..1730E

This callback has no local frame, saves or calls returning through its own ra. The ordinary RET is1730C; the two JAL x0 transfers retain the incoming return linkage. The official callback is void, so incidental a0 contents are not promoted to a new return-status API.

The first comparisons use raw unsigned a0 against2. For a0<2, RET occurs immediately. For a0>2, the function computes low8(a0-17), and only values0 or1 tail-transfer to17216 at172D8; other values RET with the narrowed a0 left by those instructions. Do not silently replace this raw32 entry behavior with only an equality test for17/18: under a nonconforming raw32 caller, values congruent to17/18 modulo256 can take this path after the initial unsigned comparison. The official uint8 parameter declaration bounds conforming values; actual physical caller ABI is still unbound.

For a0=2, nonzero raw a1 immediately tails to17216 without a buffer read. Otherwise it reads LBU rxBuf+1 and compares against2; on mismatch it tails to17216. Only after that match does it read rxBuf+2, then separately fresh LBU RF base+10, and compare. Only after that match does it read rxBuf+3, then fresh LBU RF base+11, and compare. Every mismatch tails to17216. After all matches, a0=0 and a JAL x0 transfers to171C2 at17308.

There is no null check, received-length check, clamp, buffer copy or content authentication in this body. The reads are conditional and ordered; do not eagerly read rxBuf+1..3, cache both RF bytes together or snapshot the input. Aliasing between rxBuf and RF state must preserve this order. The tails receive actual register state at their transfer sites; no invented zero/default arguments or result processing may be inserted. The32-bit tails and internal branch prefixes remain observable even though the declared callback is void.

## Evidence and remaining limits

Important facts above are tied to exact sites in static-evidence.json. R9 retained official declarations are separately hash-guarded; no current network lookup was made. Static descriptors, access address and CRC values are not credentials or evidence of RF connectivity. Native artifacts will be checked only after actual API/RED readiness, with genuine source snapshots and no target execution. The future whole unit's six-body632B/213-instruction counts, companion routines and closure metadata must not be presented as independent semantic coverage of this three-body review.

No firmware-ready claim follows from emitted object equality. RF RAM extent/ownership, resident ROM effects/version, actual SDK-to-hardware binding, callback buffer lifetime and execution, final layout and OTA/flashability remain unverified. This worker writes only the independent-rf-init evidence directory and never modifies the product.

## Independent native RED/GREEN

The combined target_rf_runtime unit contains six functions/632 bytes/213 instructions. Its completion/retry/producer routines are metadata only here. Independent behavior coverage remains the three bodies/322 bytes/109 instructions above, with seven I-form PC pairs and three32-bit JAL edges. The whole unit metadata is two public stable symbols1730E/173BC, one undefined __tsl9_rf_state and52 relocations; do not report all24 unit pairs or the fourth edge as independently reviewed behavior.

Before the parent replaced the source, native copies of RED C/header/verifier were saved. GREEN C/header/verifier were copied after readiness. snapshot-manifest.json records six exact copies, immutable parent red-snapshot references, and RED-time model provenance. RED C SHA256 is2bb9f30dd4ff5845704d93875aaf7b9f77579816e193210d9a02afd68004767d; GREEN C SHA256 is152de7ddd39bc01bd47c6667498bc20a557be264753bf2cf51ba56fc85f32e48. The common header SHA256 is03fb7da4b51eb06caa73af4e5a80b8b54fa74dfdfb2d3a77730a074e3c6cc63c and verifier SHA256 ise85985c56e0ef93a590986b280f74ef34f4ab6287e586de30d99f6465e19ac2a. The copied parent verifier is retained provenance; this worker executes its own Python ELF checker.

Independent Clang18 compilation uses freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17, warnings as errors and no relaxation. Neither output is executed. red-c.json/red-cpp.json retain actual exit1 and three mismatches against the genuine wrong-RET fixture. Both raw RED objects are1448 bytes, SHA25666e5a6d82922fe71888f9078264806facb9852440d794feae9c627153a42dad1. The fixture's explicit undefined RF name and zero relocations are metadata, not proof of actual references.

green-c.json/green-cpp.json retain actual exit0, all three original body matches, seven PC-pair proofs and three direct-edge proofs. Both raw compiler objects are3824 bytes, SHA256d11d8483d2c34bc7868b79bd44136b82a1fcbf5752a8b6d70eec3a77c6690880. The parent4336-byte ld-r unit is distinct from these raw objects. Each compiled unit has six functions/two globals/one UND/52 relocations and no allocated non-executable or writable data.

For the reviewed bodies, only the56 bytes in seven PC pairs and12 bytes in three JAL instructions are normalized. Opcode/register/rd bits, target identity and the actual AUIPC anchor are independently checked before normalization. The other254 bytes match literally, retaining every ROM load/call, branch, buffer/state access, descriptor store, frame and epilogue. RAM HI references retain exact addends0/9/10/11 to the sole UND RF base; the task/status callback pairs point to actual defined functions. JAL ra versus JAL x0 tails and all direct targets are preserved. This is emitted-instruction evidence, not execution or confirmation of ROM effects.

## Independent full-platform preservation

platform-input preserves native copies of28 current C/header/verifier dependencies and two compact parent receipts. platform-snapshot-manifest.json records all30 copies. The fixed original BIN is hash-guarded, not duplicated. audit_bindings.py independently parses the actual linked-relocatable ELF artifacts, retained R41 references and old raw objects; it does not rely on omitted/truncated producer stdout or execute target code.

| Platform | C | C++ |
| --- | --- | --- |
| Bytes |40108|40228|
| SHA256 |c86a6641894663ccfb080cdfb0962631ec24107ada5c28edcda638be8968c439|abe960e7670ee0589f2be3ea700b6e7d058f77987211e4fdce558e8a44fb75c3|
| Definitions / UND / relocations |26 public+2 hidden /37 /309|same|

Both platforms independently pass the same three-body322B, seven-pair and three-edge checks. The existing8E82 R17 at offset310 now resolves to defined173BC. __tsl9_rf_state remains one UND symbol with no allocation. All12 old raw object SHA256 values are unchanged in each language. All131 existing FUNC names preserve their literal body bytes: these represent129 physical bodies plus two existing aliases, rather than131 separately implemented bodies.

The two GLOBAL/HIDDEN aliases18E96/18FC6 are separately checked against their actual targets for identical section, value and size. The observed82-word vector data and all62 relocation target identities remain unchanged. All353 bytes of prior allocated non-executable data are preserved, comprising12 clock bytes,328 vector bytes and13 advertising bytes; no new data was allocated. No RELAX relocation or writable allocation appears. This does not prove physical vector count/placement, RF state layout ownership or final linking.

There is no new finding requiring source changes. Completion/retry/producer behavior remains another reviewer's scope; its unit/platform metadata and linkage are not substituted for independent semantic evidence. The37 unresolved dependencies and physical ROM/core/callback/OTA conditions still prevent a flashable-firmware claim.

The final seal is recorded before the parent's separate R42 product copy, while the user product remains the R41 manifest c7b422430d22f48e28fbd3495665f398195d23fbaebbbb5ec3efc228d24173d8. It describes the frozen native producers and independent evidence at that phase. A later parent product copy is not attributed to this worker and does not rewrite this sealed receipt.
