# R37 independent clock/reset and interrupt initialization contract

Scope is the fixed server Runtime V4.1.00 BIN at base8000, SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. Canonical JSON SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8, fresh read-only r2 decode and actual BIN bytes agree for every instruction selected below. static-evidence.json retains complete addresses, bytes, hashes, branches, call operands and interrupt-register write order. No original or authored target code is executed/emulated; no network, hardware, peripheral traffic, installation or secret-range inspection is involved.

## Full boundaries

| Function | Half-open range | Instructions | Bytes |
| --- | --- | ---: | ---: |
| Board initialization candidate |9A20..9AB0|46|144|
| Word+18 helper |18E78..18E96|12|30|
| Word+1C helper |18E96..18EB4|12|30|
| Word+0C helper |18EB4..18ED2|12|30|
| Word+10 helper |18ED2..18EF0|12|30|

Total:94 instructions/264 bytes. Each helper has two complete paths and two RETs. The first RET after its set path does not delimit the function; the clear path that follows is essential. All helper-local branch targets remain within their listed bodies, and none calls another function or allocates a stack frame. Initialization has exactly six4-byte direct calls, all to these four helpers.

## Helper contract

Incoming a0 is a raw32 mask. Incoming a1 is tested for zero, not restricted to a normalized Boolean. Every nonzero value selects the set path. The register address is fixed for each helper:

| Helper | Actual word address | Set path | Zero-a1 clear path |
| --- | --- | --- | --- |
|18E78|40021018|fresh LW / OR mask / SW|fresh LW / complement mask / AND / SW|
|18E96|4002101C|same|same|
|18EB4|4002100C|same|same|
|18ED2|40021010|same|same|

Every executed helper path performs one fresh32-bit read and one32-bit write. The set branch uses a4 as the peripheral base and a5 for the freshly read word; the clear branch uses a5 as base and a4 for the freshly read word. Both calculate the final word in a0, write that a0, and RET with the same a0. Thus the observable scalar is the actual written word, not a synthesized success flag or the original mask. a0/a4/a5 are clobbered; a1 is not written. There are no wait loops, readbacks, barriers, additional validation or special zero-mask bypasses.

A parity reconstruction must retain these branch/register/load/store contracts. Combining set and clear calls into a cached word, assuming the intervening register is unchanged, treating every non-1 a1 as clear, or returning a fabricated status would not reproduce the observed body. Exact hardware writable-bit, reserved-bit, reset and side-effect behavior remains outside static instruction agreement.

## Initialization9A20

The function allocates16 stack bytes. It saves s2 at0, s1 at4, s0 at8 and ra at12, then loads s2=136(0x88). At9A2E it executes csrc CSR800,s2. It does not read/save the previous CSR800 value. s1 becomes02020000 and s0 becomes1000, yielding masks02020006 and101D in the calls below.

| Order / call site | Target | a0 mask | a1 | Actual word action |
| --- | --- | --- | ---: | --- |
|1 /9A3C|18E96|02020006|1|4002101C fresh read/OR/write|
|2 /9A48|18E78|0000101D|1|40021018 fresh read/OR/write|
|3 /9A52|18ED2|02020006|1|40021010 fresh read/OR/write|
|4 /9A5C|18ED2|02020006|0|40021010 another fresh read/AND-complement/write|
|5 /9A66|18EB4|0000101D|1|4002100C fresh read/OR/write|
|6 /9A70|18EB4|0000101D|0|4002100C another fresh read/AND-complement/write|

The two apparent set/clear reset pulses are consecutive normal calls with no explicit delay or readiness polling between them. The second half of each pair uses another live read; an initial register snapshot cannot stand in for both. The two enable-register updates are not subsequently undone by this function.

After all six helpers return, the function sets a5=E000E000 and emits this exact ordered sequence. There are no MMIO reads or read/modify/write operations in this suffix:

| Site | Address | Width | Value in hexadecimal |
| --- | --- | ---: | --- |
|9A78|E000E42D|U8|00|
|9A7E|E000E104|U32|00002000|
|9A86|E000E424|U8|20|
|9A8C|E000E104|U32|00000010|
|9A94|E000E427|U8|30|
|9A9C|E000E104|U32|00000080|

These are three individual word writes to the same address, interleaved with three byte writes at distinct addresses. Do not coalesce them into one enable value, widen a byte write, use a word readback/OR, or reorder priority-like bytes after their corresponding enable-like word. Raw instruction evidence establishes the stores; the controller's effective write-one semantics or physical IRQ assignments need separate hardware/ROM evidence.

At9AA0 it executes csrs CSR800,s2 with0x88, then restores ra/s0/s1/s2 and sp+16 and RETs. Clear-then-set is not a saved-state restore: bits that were clear before entry are nevertheless requested set at the end. Physical interrupt-masking meaning, CSR write effects and pending-interrupt delivery remain unknown. There is no rollback/cleanup branch: if a helper does not return, the already executed prefix and CSR clear remain and subsequent writes/final set do not occur.

The suffix does not modify a0 after the sixth helper. Initialization therefore retains the final helper's actual written word at4002100C in a0. This is an incidental observed return register value, not an established application-level return prototype or success indicator. The caller must not infer a Boolean result from it.

## Cached SDK interpretation and limits

The guarded cached official wch-ch32v20x.h describes RCC words at offsets18/1C as APB2PCENR/APB1PCENR and0C/10 as APB2PRSTR/APB1PRSTR. This supports a candidate clock-enable/reset role; it does not prove physical MCU identity, chip revision or every mask bit's function. In particular the cached header does not establish names for every bit present in02020006. The raw mask and complete instruction sequence remain the oracle instead of silently assigning all peripheral names from a neighboring SDK.

The E000E4xx byte and E000E104 word addressing is compatible with a priority/interrupt-enable controller interpretation. Merely correlating byte offsets or bit positions with the prior observed vector indices does not prove the physical interrupt controller, fast-save mode, priority encoding, active vector layout or board wiring. This review does not enable or exercise any peripheral.

## Reconstruction strategy and outstanding proof

Define the actual9A20 body under the stable asm symbol tsl9_runtime_unported_9a20 already referenced by R36, with four real private helper definitions and six symbolic4-byte JAL relocations. A readable C API name may use that explicit asm alias without changing the bound symbol. Preserve both helper branches and their actual scalar/register effects; no empty implementations, dummy MMIO provider or new physical ABI is a substitute for native-body evidence.

This addition closes the9A20 symbol dependency once the native binding below is verified. It does not resolve the remaining initialization/feature functions, SRAM layout, ROM/callback identity, IRQ/core ABI, stack ownership, board compatibility or OTA format. No complete linked image or flashable BIN is claimed.

## Independent native RED/GREEN results

snapshot-manifest.json records exact native copies of the provided RED and GREEN target_board_init.c/.h, retained under red-input/src and green-input/src. GREEN source SHA256 is84745b36ea6e8053d8464c8e6ec212ee7e159254d02996ae33b8032ad812fb4c; header SHA256 is c60fcd7fed56f57119ba82798a0e308a93db21909a1d8ff1615946f5e38255c0. The actual C source contains readable native assembly, full helper branch tails, separate text sections and explicit asm names for C/C++ linkage. The public C name tsl9_board_clock_irq_init is bound by the header's asm alias to the existing tsl9_runtime_unported_9a20 symbol. Review requested no source change.

The independent verifier compiles copied source as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17 under Clang18, with warnings as errors and no relaxation. It inspects emitted ELF bytes/relocations without executing them. Full flags and source/compiler/readelf/artifact hashes are in red-c.json, red-cpp.json, green-c.json and green-cpp.json; execution-status.json preserves actual verifier exits.

| Independent check | C | C++ |
| --- | --- | --- |
| Wrong-MRET RED |5 scoped mismatches, actual exit1|5 scoped mismatches, actual exit1|
| GREEN |5/5 bodies and6 JAL proofs pass, actual exit0|same|
| Raw compiler object bytes |2020|2020|
| Raw object SHA256 |8f9f09c2506bb53ca31277452103126200ebae12d51291943a22c5a1c9c3ed85|same|

Each30-byte helper is literal-byte exact across both paths and has no relocations. The144-byte initialization body is relocation-aware: only the six4-byte direct JAL fields are normalized for byte comparison, and every relocation is separately proven as type17 with RA link operand, zero addend, correct site and actual defined helper target. All CSR operations, immediate values, register side effects, stack accesses and byte/word MMIO writes remain unmasked and exact. This proves instruction emission, not physical clock/reset/controller effects.

The shared unit also contains calibration19490 and watchdog9E66 under another reviewer's scope. Here their presence is checked as unit/binding metadata only; the independently claimed body coverage remains94 instructions/264 bytes. The raw unit has3 public definitions,0 undefined symbols,6 relocations and no allocated writable section or RELAX relocation. The parent's2476-byte artifact is a later ld-r unit, distinct from the2020-byte raw compiler object.

## Independent integrated-platform checks

audit_bindings.py independently parsed complete parent platform receipts and their actual eight-component ET_REL objects. It rechecked the five scoped bodies and six helper JALs and compared prior R36 artifacts. platform-bindings.json retains the evidence:

| Platform | Bytes | SHA256 |
| --- | ---: | --- |
| C |23548|bc712041eccec8d24abe110eac16fd86759492d57d7d3fd1e01718479aac570e|
| C++ |23668|ad7644e701262c745c29ac8b8cd0b5b25ea61c36d54753ddbc03a981631ee660|

Both platforms contain17 public definitions,27 remaining undefined obligations and171 relocations. The undefined set is8 layout symbols plus19 explicitly named actual unported functions. No allocated writable section or RELAX relocation supplies a guessed implementation.

The existing initializer tsl9_entry_init_922e+8 retains its R_RISCV_JAL type17 and stable tsl9_runtime_unported_9a20 target; that target is now an actual defined144-byte function. The corresponding+12/+16 references to calibration/watchdog also resolve to defined functions, checked here only as binding metadata. More definitions do not establish physical ABI or complete application behavior.

All86 prior R36 function bodies match their prior emitted literal bytes in both languages. The observed82-word vector section retains identical data bytes and all62 relocation target identities. This describes the artifact's observed block; physical IRQ-table extent and hardware numbering remain unproven. Source/tool/artifact SHA256 guards match before and after the platform audit. These checks preserve prior evidence while adding the real clock/reset/interrupt-init body; they do not execute or initialize a physical module.
