# R38 independent GPIO reconstruction contract

This is an offline fixed Runtime V4.1.00 review. BIN base8000 SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8, fresh read-only r2 decode and actual bytes agree for the selected instructions. static-evidence.json preserves full bodies, exact addresses/bytes, call/tail widths, callback PC pair and register/read/write contracts. No original or authored target code is executed/emulated; no network, hardware/peripheral traffic, Flash operation, installation, identifier reading or excluded-secret analysis occurs.

## Complete boundaries

| Function | Half-open range | Instructions | Bytes |
| --- | --- | ---: | ---: |
| GPIO initialization candidate |9B2C..9B6C|23|64|
| Flag-gated output XOR |9B14..9B2C|7|24|
| Stack specification wrapper |9A02..9A20|12|30|
| Full GPIO nibble configuration |18CDC..18D9E|61|194|
| Flag-gated set word |9ACE..9AE0|6|18|
| Scheduled flag/reset callback |9AB0..9AC2|6|18|

The six-function scope totals115 instructions/348 bytes. Two separate original-gp context instructions at183FE..18406 add2 instructions/8 bytes, listed separately. No instruction from the distinct Flash function beginning9B6C is included. The RET18D8A does not end18CDC: required low/high branch tails at18D8C and18D94 continue through18D9C, making18D9E the complete endpoint.

The original gp pair yields20004000. Thus gp+176 is200040B0 and the pointer slot gp+84 is20004054. These are original-layout identities; physical SRAM ownership and initialized pointed-to objects remain separate obligations. None of these six bodies reads or writes a CSR, masks interrupts, installs a vector or establishes gp/sp.

## Initialization9B2C and callback address

The exact prefix first SB-clears gp+176 at9B2C, computes gp+84, and LW-loads the pointer there at9B34. Only then does it allocate16 stack bytes and save ra at12; it LBU-loads byte3 of that pointer and tests bit0x10. There is no pointer/null/span guard or rollback of the earlier flag write.

If that bit is set, it prepares a0=callback9AB0, a1=0, a2=5000 and a3=0 and calls9102 at9B54. The literal5000 is confirmed; its time unit and scheduling semantics belong to the scheduler review. The caller does not test the returned scalar before continuing. The callback address is built by AUIPC9B4C plus ADDI9B50 with-156, resolving9AB0 in the original image. These are function offsets32/36 (0x20/0x24), not offset16.

Both paths prepare a0=40010800, a1=2 and a2=16, then use a true2-byte C.JAL at9B64 to9A02. After return they restore ra, deallocate16 and use a true2-byte C.J at9B6A to9ACE. That tail must keep rd0 and the original caller's restored RA rather than becoming another linking call. The callback PC pair must become an actual symbolic HI20/LO12_I pair to the new defined callback, with its LO anchor at the same actual AUIPC; retaining the original numeric address or masking the pair without proving the new target is insufficient.

## Flag gates and scheduled callback

9B14 freshly LBU-reads gp+176. Any nonzero byte skips all GPIO operations; zero causes one LW of4001080C, XOR with2, then one SW to4001080C. It does not use incoming a0 to choose the operation. The read/modify/write is unprotected and not an atomic GPIO toggle. No argument validation, state normalization or retry is present.

9ACE separately and freshly LBU-reads gp+176. A zero byte causes SW value2 to40010810; any nonzero byte returns without that word store. This is a direct word write, not a cached output-word update.

9AB0 unconditionally loads1 and SB-writes gp+176 first, then SW-writes2 to40010814. The RAM-state publication precedes the GPIO word store. The three leaf bodies do not allocate stack or change a0. The addresses are compatible with output/set/reset roles; physical peripheral semantics and external circuitry are not proven here, and no LED, mute, vehicle-control or other product feature is inferred merely from these stores.

Initialization's final tail rereads the flag through9ACE. Consequently the flag is not held as one entry-time snapshot across the scheduler call and configuration. Possible callback/interrupt interleavings and read-to-store races remain the original sequence rather than being repaired or claimed atomic. If an earlier callee does not return, later configuration/tail operations do not happen and already executed writes remain.

## Stack specification wrapper9A02

It allocates32 bytes, stores incoming a1 as U16 atsp+4, writes U16 zero atsp+6, writes U32 value3 atsp+8, writes incoming raw32 a2 atsp+12, and saves ra atsp+28. It passes a1=sp+4 to18CDC while leaving a0 as the incoming port base, calls18CDC at9A16 with a4-byte JAL, then restores ra/sp and RETs.

The12-byte specification layout is pin U16@0, zero U16 padding@2, speed U32@4 (value3), and mode U32@8 (raw incoming a2). Only those listed local bytes and the saved RA are written; a whole-frame zero initialization would fabricate additional state. The pin mask is truncated by SH, whereas mode retains the full raw32 value. The actual initialization call supplies pin2/mode16. No retained pointer, deferred use, helper prototype or status return is invented from this synchronous stack object.

## GPIO helper18CDC: input capture and alias order

It has no stack frame, calls or CSR operations. It reads the specification in this exact order:

1. LW raw32 mode from incoming a1+8 into a5.
2. Compute mode&0x10 and mode&15. Only if bit0x10 is set, freshly LW-read speed at a1+4 and OR it into a6; otherwise that speed field is not read.
3. LHU-read pin mask at a1+0, overwriting a1 with the resulting U16.

There are no further specification-pointer reads. a6 is therefore(mode&15) OR optional raw32 speed, with no final nibble clamp. A malformed speed word could carry bits outside one nibble; the body does not enforce an enum/range and must not silently mask it. All these input reads precede any GPIO configuration-word load or pin word write. If specification storage aliases observable state in another caller, that read order matters. Do not read the whole structure eagerly or move the pin/speed reads past GPIO operations.

Incoming a0 remains the port base throughout; it is not overwritten with a success scalar. a5 retains the raw mode, and the per-pin mode comparisons use exact raw32 equality with40(0x28) and72(0x48), not just the low nibble. Argument/temporary registers are used according to the instruction body; no normal C return prototype or undocumented register preservation is established solely by the name.

## Two complete nibble loops

If pin&FF is zero, the entire low half is skipped, including its configuration read/write. Otherwise it freshly LW-reads port+0 once and iterates indices0..7. Each selected pin clears exactly F shifted by4*index in the cached word and ORs a6 shifted by that same amount. RV32 shifts use their ordinary low5 shift-count behavior, and the bounded indices yield nibble shifts0..28. The code adds no clamp after shifting a6.

For each selected pin, before the final configuration-word store, raw mode40 causes an individual SW of the pin bit toport+20. Otherwise the tail18D8C checks raw mode72 and, when equal, SW-writes the pin bit toport+16. The loop then increments. Only after all8 iterations does18D3A SW the accumulated configuration word toport+0. There is one initial word read and one final word write for this nonempty half, not one configuration store per selected pin.

It then compares the U16 pin mask with255. If no high bit exists, it returns at18D8A. Otherwise it freshly LW-reads port+4 **after all low-half writes**, and iterates indices8..15 using nibble shift4*index-32. Selected pins update a cached high word, with individual mode40 SWs toport+20 or mode72 tail18D94 SWs toport+16. After all8 iterations18D88 SW-writes the final high word toport+4, then RETs.

Both tails jump back to their own loop increment, and must not be omitted after the first RET. Do not prefetch both configuration words at entry, combine per-pin set/reset writes, interleave a final configuration store differently, or force a read/write for an empty half. This is raw ordered MMIO logic, not proof of coherent hardware snapshots or atomic multi-pin updates.

For the concrete wrapper call pin2/mode16/speed3, a6 becomes3, only the low half is accessed, and its configuration update is(oldword AND complement F0) OR30. Mode16 triggers neither of the mode40/72 pin writes in18CDC. A subsequent flag-gated word write is performed separately by the9ACE tail. This concrete arithmetic is an instruction-level implication; no physical pin function, voltage, board connection or flashing compatibility is established.

## Native reconstruction and review boundary

Use real freestanding RV32 C/assembly bodies for these six functions, maintain the existing asm symbols tsl9_runtime_unported_9b2c and tsl9_runtime_unported_9b14, and use actual named local helpers/callbacks. Verify the callback HI23/LO24 anchor,4-byte direct JALs to scheduler/GPIO core,2-byte RA-link C.JAL to the stack wrapper, and2-byte rd0 C.J tail to9ACE. The scheduler9102 full body is another reviewer's scope; its180-byte original slots at2000BE08 should remain an explicit __tsl9_scheduler_slots layout obligation, not a dummy array to complete a final link.

The completed native checks below preserve old R37 function/table bytes and verify actual target bindings independently of the parent summary. The result remains an inspectable reconstruction; original execution, scheduler time units, RAM/callback validity, ROM/core/IRQ ABI, complete initialization, physical GPIO/board behavior, OTA packaging and a flashable final BIN remain unresolved.

## Independent native RED/GREEN

Exact native copies of provided target_scheduler_gpio.c/.h RED and GREEN inputs are retained under red-input/src and green-input/src. snapshot-manifest.json verifies original/copy SHA256 equality. GREEN source SHA256 is9aa47db0974e52f219ddb621780064df56fc0dc63af7f3026becbc086fca668e; header SHA256 is488184b0f455a5d765643ab1887014c297af100eae3021ece7348c31346cc840. The actual source preserves readable original native instructions, separate text sections, stable asm names, callback relocation and complete branch tails. No source change was requested by this review.

The independent verifier compiles frozen source as freestanding RV32IMAC_Zicsr/ILP32 C11 and C++17 under Clang18, with warnings as errors and relaxation disabled. It parses emitted ELF without executing it. Compiler flags, exact source/compiler/readelf/artifact hashes and results are in red-c.json, red-cpp.json, green-c.json and green-cpp.json. execution-status.json preserves actual verifier exit codes.

| Independent check | C | C++ |
| --- | --- | --- |
| Deliberately wrong MRET RED |6 scoped mismatches, actual exit1|same|
| GREEN |6/6 bodies plus4 flow and1 callback-pair proofs pass, exit0|same|
| Raw compiler object bytes |2576|2576|
| Raw object SHA256 |76bd09393aac967f4ec5b8d7d5145b2b84f40d344d01b0c614717d9cb8adb81e|same|

The toggle, full GPIO core, gated set and scheduled reset bodies are literal-byte exact. Initialization and the stack wrapper are relocation-aware: only the four symbolic direct-flow fields and one8-byte callback PC pair are normalized, with every relocation proven separately. Both4-byte JALs have type17 and RA link; the2-byte wrapper C.JAL has type45 and RA link; the2-byte tail C.J has type45 and rd0 semantics. Every target is an actual defined function. The callback HI23 points to the actual defined tsl9_sgpio_expire_9ab0, with LO24 anchored to its actual initialization AUIPC at offset32, while opcode/register fields are retained. Unmasked loads, stores, widths, loop bounds/tails, GP reads, stack layout and scalar operations match the fixed BIN exactly.

The raw unit has2 public definitions, one undefined __tsl9_scheduler_slots and10 relocations, with no allocated writable section or RELAX relocation. Its scheduler body and two scheduler address pairs are another reviewer's semantic scope. The parent's3056-byte artifact is a separate ld-r unit; the2576-byte raw compiler objects are a different artifact stage. Unit metadata is not a claim of independently verifying all648 bytes or scheduler semantics here.

## Independent full-platform checks

audit_bindings.py parsed complete parent receipts and actual nine-component ET_REL artifacts, then repeated the six GPIO-body and flow/callback-pair checks. platform-bindings.json retains all evidence:

| Platform | Bytes | SHA256 |
| --- | ---: | --- |
| C |25740|127797a57e45bde017bbb8ed29963cacc32490f881222cb4ca26059eff1ec387|
| C++ |25860|9bea8fd030611b378cf2c12dc6764b33352ffb9fd8a18a803c1dfed3e00b5b0f|

Both have19 public definitions,26 remaining undefined obligations and181 relocations. The undefined set is9 explicit layout symbols plus17 actual unported-function names. __tsl9_scheduler_slots remains undefined, with two HI23 references checked as metadata only. No dummy SRAM allocation, allocated writable section or RELAX relocation fills that layout gap.

The existing initializer tsl9_entry_init_922e+26 retains a type17 call to stable tsl9_runtime_unported_9b2c, which is now a defined64-byte body. The CAN consumer tsl9_entry_can_consume_12a68+196 retains its type17 call to stable tsl9_runtime_unported_9b14, now a defined24-byte body. These close the corresponding previous symbol dependencies without inventing physical semantics.

All93 prior R37 function bodies remain literal-byte identical in both integrated artifacts. The observed82-word vector section's bytes and62 relocation target identities also remain unchanged. This preserves the observed artifact block without claiming physical table extent or interrupt numbering. Source/tool/artifact hashes matched before and after inspection. These native and metadata checks do not execute GPIO, dispatch callbacks or establish an OTA-ready image.
