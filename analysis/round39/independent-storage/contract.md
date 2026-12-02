# R39 independent Flash-controller contract

This is a static fixed Runtime V4.1.00 review, not a Flash operation. BIN base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8, fresh read-only r2 decoding and actual bytes agree for all selected instructions. static-evidence.json retains every address/byte, exact bounds, five direct calls and all status loops. No original or authored target function is executed/emulated; no network, hardware, Flash/BLE/CAN/UART operation, identifier read or excluded-secret analysis occurs.

## Complete scope

| Function | Half-open range | Instructions | Bytes |
| --- | --- | ---: | ---: |
| Flash-controller wrapper |9B6C..9BAC|23|64|
| Status-word write |18BE4..18BEC|3|8|
| Ordered key writes |18BEC..18C0A|10|30|
| Control lock-bit OR |18C0A..18C18|6|14|
| Page erase candidate |18C18..18C46|19|46|
| Page program candidate |18C46..18CAA|38|100|

The independent six-body scope is99 instructions/262 bytes. All local branches remain within their complete bodies. No instruction at or beyond18CAA is selected. The separate configuration helpers and identity-related935C/9312/9298 chain are outside this review and are not followed.

The concrete register addresses are controller base40022000, key words40022004 and40022024, status4002200C, control40022010 and address40022014. Every controller access in these bodies is32 bits. Flash-controller names describe a candidate role supported by the instruction pattern; they do not verify the physical MCU/controller revision, memory map, timing or legal target ranges.

## Wrapper9B6C: exact order and prefix

It allocates32 stack bytes and saves s0 at24, s1 at20 and ra at28. It copies incoming raw a0(destination) to s1 and stores incoming a1(source pointer) atsp+12. It loads s0=136(0x88), executes csrc CSR800,s0 at9B7C, and makes exactly these five4-byte JAL calls:

1.9B80 calls18BEC for the ordered key writes.
2.9B88 calls18BE4 after setting a0=49(0x31).
3.9B8E calls18C18 after restoring a0 from the original raw destination s1.
4.9B96 calls18C46 after freshly LW-reloading a1 fromsp+12 and again restoring a0 from the original raw s1.
5.9B9A calls18C0A without preparing a new a0.

Only after the final call returns does9B9E execute csrs CSR800,s0. It restores ra/s0/s1 and sp+32 and RETs. The previous CSR value is never read or saved: clear-then-set0x88 is not a saved-state restore. No result/error scalar from any callee is inspected. The source pointer reload after erase is retained, rather than assuming a1 survived or reading a cached local pointer early.

If a busy loop never exits, neither the later lock operation nor final CSR set occurs. Already completed key/status/control/address/data writes remain; the body has no timeout, failure cleanup or rollback path. Physical interrupt-mask meaning and exceptional trap behavior are not established. This review does not run a busy-loop fixture or simulate any Flash operation.

## Key, status and lock helpers

18BEC computes two fixed controller key words in a3/a4 and SW-writes the first then second to40022004, followed by the first then second to40022024. It performs no controller read, precondition check or confirmation. a0 is unchanged. Exact constants and encodings are retained in the raw static evidence; they are controller algorithm constants, not identity data.

18BE4 directly SW-writes incoming raw a0 to4002200C and RETs. It performs no read/modify/write or truncation. The wrapper's value is0x31; a physical write-one-to-clear interpretation is not proven merely by this store. The helper retains a0 as the stored word.

18C0A freshly LW-reads40022010, ORs0x8000, SW-writes it back and RETs. It does not change a0, poll completion, change a second lock register or restore an earlier control snapshot. Other control bits are preserved from this fresh read, subject to actual hardware effects.

## Erase candidate18C18

The exact sequence is:

1. Fresh LW of control40022010.
2. Align a0 down to a256-byte boundary with raw32 AND FFFFFF00.
3. OR control with00020000 and SW it to40022010.
4. SW aligned a0 to40022014.
5. Fresh LW of40022010, OR40 and SW it back.
6. Repeated fresh LW of status4002200C, AND1, and branch back while nonzero.
7. After that loop exits, freshly LW-read40022010, AND FFFDFFFF and SW back, then RET.

The final mask is produced by LUI FFFE0 then ADDI-1: FFFE0000-1=FFFDFFFF. It clears only bit17 and must not be miscomputed as FFFEFFFF. The body does not explicitly clear the40 start bit or restore the full previous control word. Hardware auto-clearing and reserved-bit behavior remain unknown.

There is no initial busy wait before the mode/address/start writes, no range check, no alignment rejection, no timeout and no error-bit decision other than status bit0 controlling the loop. The returned a0 is the aligned destination, not a success code. Any operation-level error semantics are outside these bytes.

## Program candidate18C46: shared status and counter seed

It freshly LW-reads40022010, aligns incoming a0 down with FFFFFF00, ORs control with00010000, and SW-writes control. It then polls status4002200C twice in sequence:

-18C56..18C5A repeatedly fresh-LW-loads status into a5, ANDs1 and loops while nonzero.
-18C60..18C64 repeatedly fresh-LW-loads status into a5, ANDs2 and loops while nonzero.

The second loop's exit leaves **a5=0**, regardless of unrelated status bits. There is no explicit LI0 for the subsequent byte offset. That actual masked poll result seeds the program counter. The body establishes a4=40022000 and a2=256 and executes the following per-word sequence:

1. Compute a3=a1+a5 using ordinary RV32 addition.
2. Fresh LW a6 from[a3].
3. Compute a3=a0+a5.
4. SW a6 to[a3].
5. Repeated fresh LW of4002200C into **a3**, AND2 and loop while nonzero.
6. Add4 to a5; branch back while a5 !=256.

The per-word poll uses a3, preserving a5's offset. After successful polling returns, offsets are exactly0,4,...,252:64 word reads and64 word writes, totaling256 bytes. The final offset is256, but no data read/write is performed at that offset. This is not a length-dependent routine and does not accept a checked span parameter. There is no per-word status-bit0 poll or data comparison.

After the64th word's bit1 poll exits, it freshly LW-reads control40022010, ORs00200000 and SW-writes control. It then repeatedly fresh-LW-loads status4002200C, AND1 and loops while nonzero. Finally it freshly LW-reads control, ANDs FFFEFFFF and SW-writes it, then RETs. FFFF0000-1=FFFEFFFF clears only program-mode bit16; it does not clear the00200000 request bit or restore an old full control word. Physical request/flag clearing semantics remain unknown.

All five status loops across erase/program are unbounded fresh reads with no timeout, retry limit, cancellation, status snapshot cache or branch on other error bits. Their shared status address does not make them interchangeable: the two initial program loops, per-word bit1 wait and final bit0 wait occur at different precise phases and use different registers.

## Addresses, aliasing and register effects

Both erase and program independently mask their incoming destination; the wrapper deliberately passes its original raw destination again for program. Misaligned destinations are rounded down rather than rejected. Source a1 is not masked or alignment/span checked. Ordinary LW behavior for an unaligned source, access traps and valid Flash/source ranges require physical/core evidence; no safe-access fallback is invented.

All additions are RV32 modulo2^32. Because the destination base is256-byte aligned and data offsets stop at252, actual destination word addresses stay within that aligned page, even at baseFFFFFF00 (last word startsFFFFFFFC). Source-address additions can wrap for sufficiently high raw source values; source word access/alignment is not validated. A mathematical end-exclusive address of2^32 is not an additional actual store at zero.

Source words are read live immediately before each destination write, with a status wait before advancing. If source/destination/controller storage overlaps or aliases, earlier writes can affect later source/status/control reads. Do not replace this with a copied source snapshot, memmove-style buffering, coalesced bus writes or cached status/control values. No overlap/range validation or C pointer provenance contract is established by the raw input registers.

The leaf helpers do not allocate stack, save general registers or make further calls. a0 remains the aligned destination throughout program and the final lock helper; therefore the wrapper's observed final a0 is incoming destination AND FFFFFF00. It is not an established C-level success result. Other argument/temporary registers are clobbered by the actual instructions, including a2=256 at program completion. The wrapper restores its saved s0/s1/ra and stack; it does not preserve all caller argument registers or manufacture an error indication.

## Native reconstruction boundary

Use actual freestanding RV32 C/assembly bodies, five symbolic4-byte JALs and exact live word accesses. Do not execute either original or authored controller code, provide a dummy controller, test writes against hardware, emulate these target operations, or claim Flash success from compilation. Native evidence can establish literal helper instruction bytes and relocation-aware wrapper bytes only.

The parent's other configuration helpers are a separate reviewer's scope. In particular the935C call remains explicit and unknown; no identity-data chain is traversed here. __tsl9_config_records remains a real unresolved layout requirement rather than an invented array or secret-data dump. The platform checks below verify actual scoped function bindings, caller closure and preservation of the prior100 functions/vector table. RAM ownership, physical Flash/controller/core ABI, write timing, error recovery, correct application content, OTA packaging and a flashable complete BIN remain unresolved.

## Independent native RED/GREEN

snapshot-manifest.json records exact native copies of RED and GREEN target_config_storage.c/.h under red-input/src and green-input/src, verifying original/copy SHA256 equality. GREEN source SHA256 is b39725e4b04d37092b1798393f7ed7355758e1a60d0f91e0c0ad7607c84c6c96 and header SHA256 is2e67203aad7c95efd58709c08530744025dd98137a819596bc5d87a1d184e098. The actual source retains readable native assembly, original instruction widths, separate text sections, five real helper calls and all fresh status loops. No source change was requested by this independent review.

The verifier compiles frozen source under Clang18 as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17 with warnings as errors and no relaxation. It only parses resulting ELF and never executes/emulates a target function or Flash operation. Exact flags, source/compiler/readelf/artifact hashes and results are in red-c.json, red-cpp.json, green-c.json and green-cpp.json. execution-status.json retains actual verifier exits.

| Independent check | C | C++ |
| --- | --- | --- |
| Wrong-MRET RED |6 scoped mismatches, actual exit1|same|
| GREEN |6/6 bodies plus5 JAL proofs pass, exit0|same|
| Raw compiler object bytes |2748|2748|
| Raw object SHA256 |5f144a031c8a47203b7a5d119e5ccf58bc48aee19068f70008ffe369a2c2eca5|same|

The five leaf functions are literal-byte exact, including every polling load/mask/branch, loop-counter use, alignment operation, data access and cleanup mask. The64-byte wrapper is relocation-aware: only its five4-byte JAL fields are normalized, and each is separately proven as type17, zero addend, RA link and actual defined correct helper. All CSR, stack and argument-preparation instructions remain unmasked and exact. This is emitted-instruction evidence and does not establish a successful Flash transaction.

The shared unit contains ten functions/456 bytes, including four configuration helpers under another reviewer's semantic scope. Only the six-function99-instruction/262-byte coverage is independently claimed here. Unit metadata has2 public definitions,2 explicit undefined symbols (__tsl9_config_records and tsl9_runtime_unported_935c),11 relocations, no allocated writable section and no RELAX relocation. The parent's3388-byte artifact is a later ld-r unit, distinct from these2748-byte raw compiler objects.

## Independent integrated-platform checks

audit_bindings.py parsed complete parent receipts and actual ten-component ET_REL objects. It repeated the scoped six-body/five-JAL proofs, checked explicit unknown dependencies and compared prior R38 artifacts. platform-bindings.json retains the evidence:

| Platform | Bytes | SHA256 |
| --- | ---: | --- |
| C |28256|43cd2bc8c7b638c3cafeae5c3cc3342354edab8a068166b1879ce9f61c19674d|
| C++ |28376|a5a61dfa80dcfd473cf53bdb0f2a762cb1eb0421edf1bf090ad2a3a9919c4e99|

Each platform has21 public definitions,26 remaining undefined obligations and192 relocations. The undefined set is10 explicit layout symbols plus16 named unported functions. There is no allocated writable section, dummy layout allocation or RELAX relocation.

The old initializer tsl9_entry_init_922e+32 and+40 retains type17 calls to stable tsl9_runtime_unported_9e2c and tsl9_runtime_unported_14a54, now actual defined functions; those two configuration behaviors are checked here only as binding metadata. The config initializer retains exactly one type17 reference to explicit undefined tsl9_runtime_unported_935c. No935C function or downstream body is inspected or supplied. __tsl9_config_records likewise remains undefined, with no record contents inspected by this worker.

All100 previous R38 function bodies remain literal-byte identical in both platforms. The observed82-word vector section's bytes and62 relocation target identities remain unchanged. These are artifact preservation checks, not proof of physical IRQ-table extent or Flash/core/board compatibility. Source/tool/artifact SHA256 guards match before and after the audit. The result is an inspectable relocatable reconstruction with unresolved layout and functions, not a complete executable image, physically verified Flash implementation or flashable BIN.
