# R33 independent vector-block contract

[static-evidence.json](static-evidence.json) freshly audits the fixed Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc at base8000. It confirms the328-byte observed word block[8038,8180), all53 primitive instruction bodies, and19 extra entry/prefix/mtvec/code-boundary instructions. No original image execution, emulation, network, hardware, secret ranges or dispatch13E6A body is involved.

## Observed block and boundaries

The82 little-endian32-bit words contain20 zeros and62 nonzero entries pointing to61 distinct targets. The first word at8038 is8000. The52 self-loop targets, one MRET target, BB/LLE bodies and five unported targets are inside this immutable Runtime image.

The left boundary is supported by the reset's observed mtvec write803B, computed from aligned base8038 OR3 at18464..18474. The right boundary8180 is the start of decoded executable code (ADDI sp,-16). This establishes the exact observed data region used for this reconstruction. It does **not** prove a physical hardware vector-table extent of82 entries.

The cached official WCH header's CH32V20x_D8W candidate branch defines names only through index69. Indices70..81 are twelve trailing zero words in the observed block. Their role could include reserved entries or padding; this review cannot choose between those roles. Early zero indices1,4,6,7,10,11,13,15 likewise remain zero facts without invented handler meanings. A zero word must stay a zero word rather than become a fabricated no-op function.

The cached header has SHA f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b. Its recorded primary source is openwch/ch32v20x commit baef0054588f4826548429ff4e7a9257d752ef2f, EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h, as recorded in hardware/official-source-manifest.json. Its D6 default and D8 alternatives differ at some indices; using the D8W branch is an explicit candidate interpretation supported by the observed BB/LLE63/64 placement, not a verified device identity or selected board configuration.

## Slot classification

Every slot and its candidate SDK name is retained in static-evidence.json. The parallel categories are:

| Category | Slots | Distinct targets |
| --- | ---: | ---: |
| Zero words |20|0|
| Candidate image/reset entry |1|1|
| Exact C.J0 self-loops |52|52|
| Exact MRET |1|1|
| BB IRQ |1|1|
| LLE IRQ |1|1|
| Unported actual routines |6|5|

Important concrete entries are:

| Index | Original slot VA | Original target | Candidate SDK role |
| --- | --- | --- | --- |
|0|8038|8000|Image/reset entry inference|
|2|8040|1848C|NonMaskableInt_IRQn candidate|
|3|8044|18490|EXC_IRQn candidate, exact self-loop|
|5,8|804C,8058|8440|Ecall_M_Mode_IRQn / Ecall_U_Mode_IRQn candidates|
|36|80C8|12A34|USB_LP_CAN1_RX0_IRQn candidate|
|39|80D4|16D22|EXTI9_5_IRQn candidate|
|45|80EC|977C|TIM3_IRQn candidate|
|57|811C|19928|RTCAlarm_IRQn candidate|
|63|8134|18492|BB_IRQn candidate|
|64|8138|8490|LLE_IRQn candidate|

The shared8440 pointer appears exactly twice. Every other nonzero target occurs once. Unported routines remain actual unresolved functions; a native table must not point them at empty bodies, MRET, a self-loop, a generic callback or a numerical cast that falsely claims implementation.

## Primitive bodies

Each of the52 distinct default-loop targets freshly decodes as a two-byte compressed jump to its **own** address. Its exact bytes are01A0, i.e. C.J with immediate0. There is no C prologue, register save, null guard, interrupt acknowledgement, WFI, reset or return. Replacing these bodies with a general C panic handler would add behavior absent from the supplied bytes.

The one primitive at1848C is four-byte MRET, bytes73002030. It does not visibly save registers or acknowledge an interrupt. Its physical return/context behavior depends on hardware entry state or an external dispatcher that is not established by this one instruction.

All53 primitive decodes agree with canonical addr/size/bytes/opcode/type and directly with BIN bytes. This is separate from R32's LLE8490 resynchronization; no primitive in this R33 set requires that resynchronization. BB/LLE are existing real components whose detailed software-frame/call contracts are recorded in R32; their presence here does not close their physical IRQ ABI.

## Entry and prefix are separate observations

At8000 the original four-byte JAL-x0 jumps to183FE, the full reset body. The first block word points at this image-entry instruction, not directly at183FE. Therefore a relocated native table's first entry should reference the **new actual image_entry function** that performs the real jump to the existing reconstructed reset entry. A literal old address8000 would silently preserve an unrelated placement assumption.

The following bytes[8004,8038) are separately observed as twelve32-bit NOPs (13000000 each) followed by one32-bit EBREAK (73001000),52 bytes in total. Their purpose and eventual linker/header placement are not proven by the bytes. They are not a licence to manufacture a zero-filled or dummy firmware header. The normal8000 JAL-x0 transfers control away before this prefix; no claim is made about other entry paths or the purpose of EBREAK.

A new four-byte symbolic JAL entry has a relocation until the real reset target is linked. Its unlinked immediate cannot equal the original fixed relative displacement merely because its opcode/rd are right. A final link must prove the actual JAL range/placement and target; do not mark the relocatable component as a bootable image.

## Native table contract

The intended RV32 table is82 function-pointer words. Each original nonzero word should have exactly one R_RISCV_32 relocation with zero addend to an actual function symbol; the20 original zeros remain plain zero words. The repeated8440 slots must reference the same unresolved actual target. Original numerical addresses remain evidence identities, not executable casts in the new C table.

The52 self-loop bodies and one MRET body can be real naked assembly-only C components. The first-word image-entry component must really JAL-x0 to the existing reset component. BB/LLE must refer to their actual R32 functions. The five unported targets must remain explicit extern requirements pending their actual reconstruction; no silent substitution closes them.

The data-pointer/function-pointer representation and relocation checks can be established for the RV32 compiler artifact, but the complete vector/PFIC dispatch ABI, zero-word semantics, hardware table extent, priority/nesting, final layout and MCU identity remain unproved. No current source/object proof alone authorizes execution, proves valid low-RAM callback pointers, or creates a flashable firmware BIN.

## Independent actual-source and ELF verification

The actual target_vectors.c/.h define the82-word observed block, real naked image entry,53 separate primitive functions, the existing BB/LLE references and five explicit unported extern declarations. The table's index0 names tsl9_image_entry. Source review found no numerical old8000 pointer substitution or empty unported-handler fallback. The primitive symbols retain original-address identities without assigning inferred IRQ names.

The independent verifier first compiled the parent's frozen RED snapshot. [red-c.json](red-c.json) and [red-cpp.json](red-cpp.json) each record an actual exit1 after52 primitive byte mismatches: all deliberate MRET replacements were rejected. The one authentic MRET, full slot/relocation map and symbolic image-entry jump already passed in that RED artifact. The frozen snapshot omits the unchanged IRQ/reset headers, so the verifier explicitly records the current model dependency-header root; no implicit header lookup or rewritten snapshot was used.

[green-c.json](green-c.json) and [green-cpp.json](green-cpp.json) compile the corrected actual source. Both raw ET_REL objects are8292 bytes with SHA1464e6352004bd5e99e9c689013d48efbb5d283aa06602c562748ac29029c7ef. Each independently passes:

- All53 primitive bodies match original BIN bytes exactly:52 two-byte C.J0 bodies plus one four-byte MRET,108 code bytes.
- The328-byte pointer table has62 R_RISCV_32 relocations with zero addends to the expected actual symbols/sections and20 plain zero slots. Both8440 slots resolve to the same extern symbol.
- Index0 resolves to the actual new image-entry function. Its body is four-byte JAL-x0 with exactly one R_RISCV_JAL relocation to tsl9_reset_entry; there is no RELAX relocation.
- Exactly2 global definitions and8 expected unresolved symbols remain in this raw compilation unit: existing reset/BB/LLE components plus the five unported handlers. No writable allocated section is introduced.

The independent verifier resolves local section-symbol relocations to the real primitive function's section/offset rather than pretending every ELF relocation must retain a function-name string. LLVM readelf corroborates the ELF symbols/relocations. No authored function, primitive, IRQ or original code was executed. This audit covers the raw vector unit; the main verifier's additionally linked unit/platform are distinct artifacts and their sizes are not this raw object size.

Current target_vectors.c SHA256 is93cd9d3d371ad5518be1c444346b8d28d1f5f3ad67eb0572e2fcc496f5e927a5; target_vectors.h SHA256 is72ac3a7d1777f91335c264d5cc713f6bd75986d157cf45cdbe66291c87d3e436. Exact source, compiler, evidence and object identities are sealed in the receipts and final-audit.json. No final image address, native IRQ extent or physical board property is inferred from the successful relocatable checks.
