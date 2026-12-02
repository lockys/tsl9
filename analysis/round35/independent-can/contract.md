# R35 independent CAN IRQ, capture and slot-producer contract

[static-evidence.json](static-evidence.json) compares fixed Runtime raw bytes, fresh r2 and canonical decoding for **102 instructions /308 bytes**: IRQ[12A34,12A68),17 instructions /52B; capture[18ACC,18B70),53 instructions /164B; producer[129D8,12A34),32 instructions /92B. Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc and base8000 are fixed. The user's R34 manifest SHAfd08acfb43aef10579aec4e047698409b41bd20f15c466f4394ba3dbb05c72df was unchanged across this audit. No original execution/emulation, network, hardware, secret range or13E6A body was involved.

## IRQ12A34: one capture and one producer attempt

The IRQ establishes controller base40006400, then LW-loads4000640C and consumes only its low two bits. A zero result goes directly to the second MRET at12A64 without allocating stack or calling a helper. A nonzero result:

1. Subtracts32 from sp.
2. Sets a2=sp+12, a1=0 and calls the actual capture helper18ACC at12A48, retaining a0=40006400.
3. LBU-loads length from sp+22, then LHU-loads the queued ID from sp+12.
4. Sets source a1=sp+23 and metadata a3=0.
5. Calls producer129D8 at12A5A.
6. Adds32 to sp and executes MRET at12A60.

It attempts at most one message per IRQ invocation; it does not loop until the hardware FIFO is empty. The capture helper releases the FIFO before the producer scans for a software slot. When all slots are occupied, the producer simply returns and this IRQ still returns; no new backpressure or retry is visible.

The IRQ has a32-byte local frame but no explicit register-save/restore prologue. In particular its two calls overwrite ra, and the helpers change caller registers. Hardware/external interrupt context preservation is not established by this body or by an ordinary C function prototype.

## Capture18ACC: exact widths, offsets and read order

Visible inputs are a0=controller base, a1=FIFO selector, a2=output message pointer. The body computes a5=base+(raw selector<<4). It makes fresh32-bit MMIO reads at these relative registers:

| Register role, candidate naming | Relative offset | FIFO0 address with the IRQ base |
| --- | ---: | --- |
| Identifier word |432(1B0)|400065B0|
| DLC/filter-index word |436(1B4)|400065B4|
| Data-low word |440(1B8)|400065B8|
| Data-high word |444(1BC)|400065BC|

Names are supported by the cached official CAN header/source, not proof of the physical MCU or peripheral. The target bytes, not SDK source, are the behavior oracle.

The output message is20 bytes with these writes:

| Field | Offset/width | Observed value |
| --- | --- | --- |
| IDE |8/U8|Fresh identifier word AND4; raw0 or4|
| Standard ID |0/U32|Another fresh identifier word >>21, only when initial IDE bit is clear|
| Extended ID |4/U32|Another fresh identifier word >>3, only when initial IDE bit is set|
| RTR |9/U8|Another fresh identifier word AND2; raw0 or2|
| DLC |10/U8|Fresh length word AND15|
| Filter index |19/U8|Another fresh length word >>8, stored low8|
| Data[0..3] |11..14/U8|Four independent data-low32-bit reads, extracting byte0,1,2,3|
| Data[4..7] |15..18/U8|Four independent data-high32-bit reads, extracting byte0,1,2,3|

The exact write order is IDE, selected ID field, RTR, DLC, filter index, then all eight data bytes. All eight data bytes are read/written regardless of DLC. The two ID paths rejoin at18AE6; extended-ID code at18B5C..18B66 is part of the complete helper and cannot be omitted just because an earlier RET exists.

Finally it tests the raw selector again. Selector0 freshly LW-loads base+12, ORs0x20 and SW-stores it to base+12. Any nonzero selector uses a fresh LW/OR/SW at base+16. No validation limits the generic helper's selector to0/1; the actual IRQ passes0. The release is a read/modify/write, not a literal0x20-only write. Effective release/status-register semantics remain hardware-dependent.

Each executed capture path performs14 fresh32-bit MMIO reads, including its release read. Do not collapse identifier/DLC/data registers into one coherent cached snapshot or move release before output writes. The output pointer could theoretically alias other state in a different caller; this body does not add alias or span validation.

## IRQ stack/message constraints

The message begins at sp+12 in the32-byte IRQ frame:

| Message field | IRQ stack bytes |
| --- | --- |
| Standard ID |12..15|
| Extended ID |16..19|
| IDE /RTR /DLC |20 /21 /22|
| Data[0..7] |23..30|
| Filter index |31|

The helper writes **only one** ID field. On the extended-ID path it does not initialize Standard ID at message+0. Nevertheless the IRQ unconditionally reads a halfword from sp+12, not the extended-ID field, and ignores IDE/RTR/filter metadata. Therefore full extended-ID queuing is not established: the actual ID value read from that unwritten stack field is unknown. The reconstruction must not fabricate zero initialization, choose the extended field, or claim extended-ID support solely from the helper's parsing branch.

DLC is raw low4 bits,0..15. The cached SDK documents a0..8 DLC expectation, but neither this helper nor the IRQ enforces it. A DLC9 source span includes the filter-index byte; larger values can extend beyond the20-byte message/32-byte IRQ local frame. This is an unproven input/hardware precondition, not a verified observed failure or exploit. A parity reconstruction must not silently clamp to8 and still claim identical behavior.

## Producer129D8:32 slots and actual call boundary

The producer allocates16 stack bytes, saving ra at12, s0 at8 and s1 at4. It scans indices0..31 with stride12 and LHU-loads each slot's first halfword. Zero means a free tag; nonzero advances to the next index. There is no wraparound retry after32 or separate return status.

The original PC-dependent address pair is at129E2/129E6:

- AUIPC a7,1FFF9 produces PC+1FFF9000.
- ADDI a7,a7,1618(0x652) yields **2000C034** at the original PC129E2.

The32×12-byte region is[2000C034,2000C1B4). Retaining those original immediates after relocating the function would calculate a different base.

On the first free slot the exact order is:

1. SH low16 incoming a0(ID) to slot+0.
2. SB low8 incoming a2(length) to slot+2.
3. Load an indirect function pointer from address4004C at12A12.
4. Save incoming a3 metadata in s1, prepare a0=slot+3, and call the pointer at12A1C.
5. Only after the call returns, SB low8 saved s1 to slot+11.
6. Restore ra/s0/s1, sp+16, and RET.

At that indirect-call boundary a1 is still the incoming payload pointer and **a2 is still the incoming raw32 length**, even though the slot's stored length was truncated to a byte. a3 remains incoming metadata. Thus the visible call operands are destination/source/length-shaped, and a copy-like role is a reasonable inference. The physical resident function, its exact prototype, length contract, return/register behavior and data effects are not proven from this caller. No dummy ROM memcpy is supplied as proof.

The C.JALR halfword9782 links ra normally; previous r2 ESIL link-register inaccuracies must not replace its raw encoding semantics.

Metadata layout is ID U16 at0, stored length U8 at2, intended eight-byte payload span3..10 and final U8 metadata at11. The producer does not enforce an eight-byte copy length. Copy length9 already overlaps the final metadata byte, which is overwritten after return; larger lengths can cross a slot boundary. Conversely ID0 is stored as the same zero halfword used for the free sentinel. Neither case gains an invented validation/status. The code stores the occupancy tag before completing the copy; any atomicity, interrupt masking or consumer scheduling guarantees require separate evidence rather than assuming a commit-last protocol.

If all32 tags are nonzero, there is no slot write or indirect call. If the indirect callee does not return, preceding ID/length stores remain; no rollback follows. Return a0 is incidental (incoming ID on the full path, callee-dependent on the insertion path), so a fabricated success/failure scalar is inappropriate.

## Required relocation and RAM/ROM obligations

The relocated producer must use an explicit unresolved layout symbol such as **__tsl9_can_rx_slots**, with R_RISCV_PCREL_HI20 at producer offset0A and R_RISCV_PCREL_LO12_I at0E. The HI target must be that symbol; the LO relocation must anchor to the same actual AUIPC site. .option norelax and matching instruction/register widths prevent a default relaxation from changing the intended pair.

The two IRQ calls likewise need real symbolic JAL references to the actual reconstructed helpers. A native byte check may mask only those proven relocation fields while separately verifying each relocation's type, symbol, anchor and operands. Masking the old address pair without proving the replacement symbol is not sufficient.

The layout symbol must remain an explicit unresolved requirement until a real memory map establishes ownership, alignment, capacity384 bytes, initialization and compatibility with existing ROM/application buffers. Do not allocate a dummy array merely to make a final link succeed. Similarly, address4004C remains an actual external pointer-table read; a guessed ROM ABI or substitute function cannot establish physical compatibility.

No original code or authored IRQ/helper is executed by this work. Exact decoding, object bytes and relocation checks do not prove physical CAN register/FIFO behavior, valid callback pointers, stack ownership, hardware interrupt saves, board wiring, full linker placement or an OTA-ready firmware image.

## Independent source and native checks

The independent scope is exactly102 original instructions/308 bytes across the three CAN functions. Frozen RED and GREEN sources are retained under red-input/src and green-input/src, with exact source/copy SHA256 equality in snapshot-manifest.json. The shared unit contains Timer code; its behavior is outside this independent review.

GREEN target_peripherals.c SHA256 is f2b5521bb945c2edb278d4952f3edf580fd6618bad86f0c84a40c0e62b1065bb. The header SHA256 is d128f2ea6aa2093978baff0ee422a69232a5c614207af5a9e20e3b2af0d6bb85. Inspection of the actual CAN source preserves all repeated loads, branch tails, raw DLC, conditional ID writes, stack offsets and tag/copy/metadata order described above. The source uses real unresolved __tsl9_can_rx_slots PC-relative relocations rather than retaining the original PC-dependent immediate values or allocating dummy RAM. No source change was required by this audit.

Clang18 compiled the same frozen source as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17, with warnings as errors and relaxation disabled. Target code was only compiled and inspected; it was never executed. Exact command flags, compiler/readelf hashes, source identities and emitted artifact hashes are in red-c.json, red-cpp.json, green-c.json and green-cpp.json. Actual verifier exit codes are retained in execution-status.json.

| Check | C | C++ |
| --- | --- | --- |
| Deliberately wrong MRET RED |3 CAN body mismatches, exit1|3 CAN body mismatches, exit1|
| GREEN |3/3 CAN bodies and their relocation proofs pass, exit0|3/3 CAN bodies and their relocation proofs pass, exit0|
| Raw unit object |3720 bytes|3720 bytes|
| Raw object SHA256 |8674e32b8b02bb2c4d83d82e8185b57a2abdd4972276dec9e4c6727d3b5dc400|same|

The164-byte capture body is literal-byte exact, with no relocations. For the52-byte IRQ and92-byte producer, only the proven two JAL fields and one8-byte PC-relative pair are normalized. The remaining bytes match the fixed Runtime exactly; separate checks prove the JAL type17/link-register operand and actual defined helper targets, HI20 type23 target __tsl9_can_rx_slots, LO12_I type24 anchor to the same actual AUIPC, and unchanged opcode/register operands. This is relocation-aware proof, not a claim that all308 emitted bytes are literal originals at a new address.

Each raw unit has2 public definitions,2 undefined data layout symbols,46 relocations, no allocated writable section and no RELAX relocations. Those unit-wide counts do not independently verify Timer semantics. The parent's4144-byte peripheral unit is a later ld-r artifact and is distinct from these3720-byte raw objects.

## Independent full-platform binding check

audit_bindings.py independently parsed both existing six-object ld-r platform artifacts, rechecked the same three CAN bodies and all four CAN relocation records, and resolved actual table relocations. The results are in platform-bindings.json:

| Platform | Size | SHA256 |
| --- | ---: | --- |
| C |18616 bytes|a269bde8ef700141849adf822869b2ee8e6a4c6281dde5cf70f6073c62f6a4ec|
| C++ |18736 bytes|8d465adf045bebb235da9b29688caef6dc743b39481523afde6cf5a2f24d0275|

Both have13 global definitions,134 relocations and9 explicit undefined layout symbols: the7 pre-existing startup layout obligations plus __tsl9_can_rx_slots and __tsl9_timer_state. No unported-handler symbol, allocated writable section or RELAX relocation remains in either platform artifact. Slot36 in the observed82-word table has an R_RISCV_32 relocation to the actual defined tsl9_can_rx0_irq; slot45 resolves to the actual defined tsl9_timer3_irq, checked only as binding metadata here. No physical hardware IRQ numbering or full table extent is inferred from those indices.

All guarded source/tool/artifact SHA256 values matched before and after the binding audit. The platform remains relocatable, with final layout intentionally unresolved. Native object agreement does not establish physical ROM memcpy semantics, IRQ hardware saves, final stack/RAM ownership, board compatibility or a flashable firmware BIN. The extended-path Standard ID, raw DLC/copy bounds and ID0 sentinel limitations remain explicit and unchanged.
