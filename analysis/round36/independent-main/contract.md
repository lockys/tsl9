# R36 independent main and consumer contract

This is an offline fixed-image instruction audit. The oracle is the Runtime BIN at base8000, SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, corroborated by canonical JSON SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8 and a fresh read-only r2 decode. static-evidence.json preserves all selected instruction addresses, bytes, hashes, branch targets and call inventory. No original or authored target code was executed or emulated; no network, hardware, installation or excluded secret-range inspection occurred.

## Exact scope and boundaries

| Complete function | Half-open range | Instructions | Bytes |
| --- | --- | ---: | ---: |
| Infinite polling main |8180..81AA|15|42|
| Runtime entry |8FE6..8FF8|8|18|
| EXTI software-flag consumer |16D6E..16DAC|21|62|
| CAN slot consumer |12A68..12B9C|105|308|

The four-body scope is149 instructions/430 bytes. Separately named context includes the two original gp instructions183FE..18406, the two3-instruction EXTI flag writes16D3A..16D46 and16D5E..16D6A, and the two CAN producer address instructions129E2..129EA:10 additional instructions/40 bytes. These are not silently added to the four-body count.

All function-local branch destinations lie within the corresponding complete body. The first CAN RET at12B1C does not mark its end: required branch tails continue at12B1E,12B5C and12B88, with the final jump at12B9A and next function beginning12B9C. No target body at13E6A,13EFC or13F00 was selected.

## Main8180

The function allocates16 stack bytes once, storing s2 at0, s1 at4, s0 at8 and ra at12. It never restores these registers or returns. It establishes s2=20000000, s1=40003000 and s0=0000AAAA. The loop begins at8198:

1. Fresh LW a5 from[20000000], then C.JALR a5 at819C.
2. JAL ra to16D6E at819E.
3. JAL ra to12A68 at81A2.
4. SW s0 to[40003000] at81A6, writing32 bits of0000AAAA.
5. Jump back to8198 at81A8.

The low-RAM callback pointer is reloaded every iteration, not retained from entry. No argument register is explicitly prepared for it and no null guard, pointer validation, retry, delay or exception recovery is present. Its prototype, validity, hardware/ROM origin, register side effects and ability to return remain unknown. The loop depends on callees preserving its s0/s1/s2 and stack discipline; replacing it with a guessed ordinary C callback declaration cannot prove that contract. If any callee does not return, later consumers/watchdog write do not occur. The watchdog-store interpretation is a candidate peripheral role; the concrete address, width and value are confirmed bytes, whereas physical watchdog configuration and timing are not.

## Runtime entry8FE6

The entry allocates16 bytes, stores ra at12, uses a true2-byte C.JAL to922E at8FEA, then a4-byte JAL to8180 at8FEC. Its suffix restores ra, sets a0=0, deallocates16 and RETs. That suffix remains part of the original body even though the actual main has no returning path. A native reconstruction must preserve the2-byte call width or separately demonstrate any intentional change; an assembler expanding an unresolved C.JAL into4 bytes is not byte parity.

The original reset's runtime-entry binding is the8FE6 candidate. A new image may bind its explicit runtime-entry symbol to this reconstructed entry, but that closes only the symbol dependency. Initialization922E and all other layout/ROM/core obligations still need their actual implementations or explicit unresolved symbols. No complete image or physical handoff is established here.

## EXTI consumer16D6E

It allocates16 bytes and saves only ra at12. With the original gp=20004000 established by the raw183FE/18402 PC pair, the shared byte gp+360 is20004168. The two independent branches execute in this order:

-16D70 freshly LBU-loads gp+360. If bit0 is set, AND withFE, SB the cleared byte at16D80, set a0=1 and call1687E at16D84. Only after return, SB zero to gp+361 at16D88.
-16D8C freshly LBU-loads gp+360 again. If bit1 is set, AND withFD, SB the cleared byte at16D9A, set a0=2 and call1687E at16D9E. Only after return, SB zero to gp+362 at16DA2.

It then restores ra, deallocates16 and RETs. The first branch joins the second read at16D8C; the second joins the epilogue at16DA6. Other bits are preserved from each corresponding fresh read. Do not reuse the first snapshot, combine clears, move either post-call zero before its call, or fabricate rollback when a callee does not return.

The separately audited IRQ16D22 sets bit0/bit1 through individual live read/OR/SB sequences at16D3A..16D46 and16D5E..16D6A, matching the same gp-relative byte. That establishes a producer/consumer state relationship, not the physical interrupt ABI, race freedom or high-level meaning of1687E. This consumer contains no interrupt masking; an interrupt/callback may alter flags between reads or between read and write. The exact loss/coalescing behavior is left as the original instruction order, not repaired or advertised as atomic.

## CAN consumer12A68

It allocates80 bytes and saves s1 at68, s2 at64, s3 at60, s4 at56, s5 at52, s6 at48, s7 at44, ra at76 and s0 at72. The first local12-byte record is at sp+8..19; a second record/U16 scratch begins at sp+20. Unwritten stack bytes are not initialized by this function.

The original AUIPC/ADDI at12A7E/12A82 computes2000C034, the same address as producer129D8's pair129E2/129E6. Both independent raw pair calculations and fresh decodes are asserted in audit_main.py. There are32 records of12 bytes over[2000C034,2000C1B4). The consumer sets s5 to that base, s6=12, s1=0, s2=136(0x88), s3=40000, s4=1, and s7=gp+84. Each iteration computes base+index*12 and freshly LHU-loads the tag at offset0. A zero tag skips directly to the next index. Every slot is visited once per function call; this is a bounded scan, not an unbounded drain or wraparound retry.

For a nonzero tag, the exact sequence is:

1. CSR clear0x800 with mask0x88 at12AA6.
2. Fresh LW of the function pointer from4004C at12AAA.
3. Prepare a0=sp+8, a1=slot, a2=12; C.JALR at12AB4.
4. After return, SH zero to the slot tag at12AB6.
5. CSR set0x800 with the same mask0x88 at12ABA.
6. Prepare a0=sp+8 and call82C8 at12AC0.

The physical meaning of CSR800 and the ROM pointer/copy ABI remain unverified. The code does not preserve and restore the prior CSR value; it performs clear then set, so it must not be described as restoring the former mask exactly. A non-returning ROM callee leaves the CSR clear and tag uncleared; later stages do not happen. Once the ROM returns, the tag is freed before82C8 and any subsequent handlers. If82C8 returns nonzero, processing skips the rest of this record but does not restore its tag.

Assuming only the visible12-byte record layout from producer/consumer operands, the local tag is U16 at sp+8, stored length U8 at10, payload11..18 and metadata19. This is evidence about offsets; ROM data effects remain a separate unknown. The code does not validate that a copy-like callee really populated the local record. It also adds no fix for the producer's raw DLC, ID0 sentinel or unwritten Standard-ID limitation.

If82C8 returns zero, the function compares the local tag with1. For tag1 it requires length4, payload[0]=B5 and payload[1]=62, then branches on payload[2]:

-If payload[2]=0, call8202 without preparing a new a0 at12B1E; load payload[3] into a0 and call9432; set a0=0 and call9B14. It then freshly loads metadata into a0, sets a1=sp+20, a2=2, writes U16 zero atsp+20 and calls1290A. After return it rereads metadata, writes U16 one tosp+20, chooses a0=1 when metadata==2 or a0=2 otherwise, sets a1=sp+20/a2=2 again and calls1290A once more. Both calls and the live metadata reread are retained; no feature meaning is asserted for them.
-If payload[2]=5A, require payload[3]=55, freshly load the4004C pointer again, and call it with a0=sp+20, a1=sp+8, a2=12. After return, store56 tosp+26 and zero tosp+31; call12864 with a0=sp+20. Those byte writes happen after the second call and affect the second local record's offset6 and offset11 respectively.
-Any unmet comparison skips to the next slot.

For a local tag other than1, it freshly LW-loads the pointer at[gp+84] at12B88, then LBU-loads offset4 of that pointer at12B8C. It tests bit3 and skips if set; otherwise it calls14AF8 with a0=sp+8. No null guard, pointer validity, object size or high-level permission interpretation is proven. The s7 address is retained, but the pointed-to object pointer and byte are read live for each applicable record.

All paths converge on index increment12AFE; compare with32 at12B04 controls the next scan. The epilogue restores the nine saved registers and sp+80 before RET. The tag and feature pointer operands, all live rereads, scalar preparations and scratch addresses are confirmed; semantics of the external feature helpers are intentionally opaque.

## Dependency inventory and implementation boundary

The four functions contain17 call sites:14 direct and3 opaque indirect. The direct targets outside the four-body scope are8202,82C8,922E,9432,9B14,12864,1290A,14AF8 and1687E. The opaque sites are the low-RAM callback819C and two independent ROM-table calls12AB4/12B72. The exact site, instruction width and target are retained in static-evidence.json.

Recommended reconstruction for this independent scope is actual freestanding RV32 naked C/assembly bodies with symbolic direct-call relocations and an explicit unresolved __tsl9_can_rx_slots symbol shared with producer129D8. The consumer PC pair must use HI20/LO12_I anchored to the same actual AUIPC; keeping its original numeric immediates after relocation would compute the wrong SRAM base. Do not dummy-allocate records or provide empty feature/init/ROM functions to make a final link succeed.

The parent selected a larger six-function native unit, adding initialization922E and clock-update18588 under a separate independent review. Consequently922E may be an actual defined intra-unit target rather than an unported function in that larger unit. The remaining eight distinct targets outside this four-body review stay explicit obligations. This report's149-instruction/430-byte claim does not independently establish the two added implementations or any recursively called feature helper.

The native checks below distinguish literal instruction agreement from relocation-aware agreement, prove all scoped JAL/C.JAL targets and the CAN PC anchor, inspect actual full-platform runtime-entry binding and shared slot references, and preserve prior primitive bodies. Final linker placement, ROM identity/prototypes, CSR/IRQ behavior, callback validity, RAM ownership and physical boot/flash compatibility remain unresolved.

## Independent native RED/GREEN

Exact native copies of the provided RED and GREEN target_runtime_entry.c/.h are retained under red-input/src and green-input/src, with original/copy SHA256 equality in snapshot-manifest.json. The actual GREEN source SHA256 is089c354d6dbea023563d5e93d162972c553fd399470aeb8017ca7832ab1437c9 and header52233268d4007e3f61eca79b4ac7debafdd1bb93ae9f870c3e9825364310ee98. Review of the four actual source bodies preserved callback/read/write ordering, full branch tails, raw register/CSR instructions, original frame offsets and explicit unresolved dependencies. No source change was requested by this independent review.

The independent compiler/verifier uses Clang18 RV32IMAC_Zicsr/ILP32 freestanding C11 and C++17, with warnings as errors and relaxation disabled. Complete flags, source/compiler/readelf hashes and emitted-object hashes are retained in red-c.json, red-cpp.json, green-c.json and green-cpp.json. execution-status.json records the actual verifier process results; no emitted target code was executed.

| Check | C | C++ |
| --- | --- | --- |
| Wrong-MRET RED |4 scoped mismatches, actual exit1|4 scoped mismatches, actual exit1|
| GREEN |4/4 scoped bodies pass, actual exit0|4/4 scoped bodies pass, actual exit0|
| Raw object bytes |3720|3720|
| Raw object SHA256 |f995fb462e3721456bf0fb2edf98865add5d113aec5fc4d82b5791ce1dcaaacc|same|

Each GREEN raw unit has1 public definition,23 undefined obligations and31 relocations, with no allocated writable section or RELAX relocation. The parent's4224-byte artifact is a separate ld-r unit, not the raw compiler object. Unit metadata includes all six functions but independently claimed behavior remains the four-function430-byte scope.

All four scoped bodies contain symbolic relocations, so the correct conclusion is relocation-aware byte agreement. The checker normalizes only the14 proven direct-call fields and the8-byte CAN address pair, then compares all remaining bytes with the original BIN. Each call is separately checked for exact site/width, RA-link instruction encoding, type17 JAL or type45 C.JAL, target name and actual defined/undefined state. The scoped2-byte entry C.JAL points to the actual defined initialization helper. The consumer pair is separately proven as HI23 to undefined __tsl9_can_rx_slots plus LO24 to the exact same AUIPC anchor, retaining opcode/register fields. Opaque JALRs, all loads/stores/CSR operations, branches, stack offsets and immediate values remain unmasked and exact. This establishes emitted instructions, not execution or external helper semantics.

## Independent full-platform checks

audit_bindings.py parsed the parent's actual seven-component ET_REL platforms and independently repeated the four-body and relocation checks. platform-bindings.json retains the evidence:

| Platform | Bytes | SHA256 |
| --- | ---: | --- |
| C |21980|dc6f6a5026d12e4776dc446643565bd02696be4f5b6ed860703f3a9a136fda6e|
| C++ |22100|99062d9d293271192bd3d2058332bf1986acf97e0b83cc231a6f38f8407b01c1|

Both have14 public definitions,30 undefined obligations and165 relocations. The undefined set is8 layout symbols plus22 explicitly named original unported functions; no dummy callee bodies, allocated writable section or RELAX relocation fills those gaps.

The reset's HI23 relocation at .text.tsl9_reset+128 resolves to the actual defined18-byte __tsl9_runtime_entry, with LO24 anchored to that same AUIPC. This replaces the former unknown-entry symbol with an emitted original entry body, while retaining unresolved initialization/feature and physical contracts.

The producer129D8 and consumer12A68 each reference the same explicit undefined __tsl9_can_rx_slots, with their own HI23/LO24 pairs at function offsets10/14 and22/26. Both LO anchors are checked, and exactly those two HI references exist in the platform. This is a symbolic shared-layout agreement; the SRAM region is intentionally not dummy-allocated or physically validated.

The checker compared all80 prior R35 function bodies by literal emitted bytes in both platforms and found them unchanged. It also checked that the observed82-word vector section's data bytes and all62 relocation target identities remain identical to R35. These counts describe the observed artifact, not an asserted physical IRQ-table extent. Main's RAM callback, consumer sequence and watchdog-store order are preserved through the unmasked body proof; no live callback or peripheral behavior was observed.

All guarded source/tool/artifact hashes matched before and after the platform audit. The init/clock additions remain another reviewer's independent scope; they are not silently included in the149-instruction claim. This remains an inspectable relocatable C/C++ reconstruction rather than a linked executable image or flashable BIN.
