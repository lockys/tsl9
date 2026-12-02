# R31 independent startup obligations and feasibility

This review used the fixed Runtime V4.1.00 payload (SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc) and BOOT payload (SHA650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb). [static-evidence.json](static-evidence.json) freshly compares canonical instructions, r2 and BIN bytes at two complete40-instruction reset bodies plus the93-instruction Runtime SystemInit: **173 body instructions**. Four extra instructions establish both image-entry jumps and the next distinct body after each reset. This is static decoding, not original execution or emulation. No network, hardware, secret-constant ranges, or BOOT SystemInit body were inspected.

## Confirmed reset sequence

BOOT's BIN/canonical base is **0x1000**, not0. Its entry instruction is1000→2BD8. Runtime's base is8000 and its entry is8000→183FE. Applying base0 to BOOT produces a misleading1BD8 target.

| Observed quantity | Runtime [183FE,18492) | BOOT [2BD8,2C6C) |
| --- | --- | --- |
| gp |20004000|20004000|
| sp |20010000|20010000|
| Data source |1A7E0|3E90|
| Data destination, exclusive end |[20004000,20004088)|[20004000,20004068)|
| Word copies |34 (136 bytes)|26 (104 bytes)|
| Zero range, exclusive end |[20004088,2000C950)|[20004068,200099A0)|
| Zero words |8754 (35016 bytes)|5710 (22840 bytes)|
| Data plus zero bytes |35152|22944|
| Arithmetic distance from zero-end to initial sp |14000|26208|
| mtvec written value |803B|103B|
| mepc written value |8FE6|1A52|
| SystemInit direct call |18474→1849E|2C4E→2C78|
| External unconditional jump |18484→40000|2C5E→40000|

After setting gp/sp, the original performs forward LW/SW word copies, then SW zero word stores, each with an unsigned precheck and an unsigned postincrement loop. It does not call memcpy/memset. Loads precede their corresponding stores. If an arbitrary replacement linker span were unaligned, a final word could pass its stated byte-end; therefore a replacement linker contract must enforce4-byte alignment and lengths divisible by4 rather than invent byte tails. The fixed original spans satisfy those requirements. Source/destination overlap must not silently be assigned memmove semantics.

Both resets write CSR0xBC0=31, CSR0x804=3, and **set** mstatus bits0x1888 using csrs, preserving other bits. Both compute a vector base and OR3 before writing mtvec. The meaning of this mode3 and vendor CSRs is unproved; generic RISC-V reserved-mode descriptions do not establish the actual MCU. After SystemInit returns, each writes mepc and jumps unconditionally to40000, outside the corresponding supplied image. The original reset does not directly call its main address or directly fall through into mret. Later mret/mret/self-loop instructions are included in the full decoded reset region, but no ordinary fallthrough from the preceding unconditional jump is established. Their vector/exception binding is unresolved.18492 and2C6C begin the next distinct bodies.

## Runtime SystemInit [1849E,18588)

Every MMIO operation below is an actual32-bit LW/SW, with fresh reads and original instruction sites. Register role names are conveniences; MCU model, oscillator frequency and board pins are unproved.

1. Read40021000 at184A2, OR1, write184AE.
2. Read40021004 at184B0, AND F8FF0000, write184B8.
3. Read40021000 at184BA, AND FEF6FFFF, write184C4.
4. Fresh read40021000 at184C6, AND FFFBFFFF, write184D0.
5. Fresh read40021004 at184D2, AND FF80FFFF, write184DC.
6. Write009F0000 to40021008 at184E2.
7. Read40021000 at184E8, OR00010000, write184EE.
8. Poll40021000 at184F6, consuming bit17. Increment the local counter after each read. Exit on set bit17 or counter==4096. There are at most4096 reads in this first poll loop.
9. **Fresh read again** at18510, consuming bit17 at18516. A4096th unready poll followed by a ready fresh read proceeds. A ready last poll followed by an unready fresh read returns. Never substitute the saved poll result or treat timeout as an unconditional failure.
10. If fresh bit17 is clear, return without the later PLL/config operations.
11. Read/write40021004 unchanged at1852A/18532, then independently read/write unchanged at18534/18536. These two no-op value updates are still MMIO effects; do not combine/eliminate them.
12. Fresh CFG OR400 at18538/1853E; fresh CFG AND FFC0FFFF at18540/18544; fresh CFG OR00290000 at18546/1854E.
13. Fresh CONTROL OR01000000 at18550/18558.
14. Poll CONTROL bit25 at1855A/18560 with **no native timeout**.
15. Fresh CFG AND FFFFFFFC at18564/1856C, then fresh CFG OR2 at1856E/18574.
16. Poll fresh CFG bits0xC until they equal8 at18578/1857C, again **without a native timeout**, then return.

Partial known masks are consumed only for decisions: bit17, bit25, and switch bits0xC. Known-bit mismatch can disprove switch equality before all bits are known. Read/modify/write operations propagate known bits forced by AND/OR, including unchanged writes with unchanged knowledge. A provider failure preserves all earlier actual MMIO effects and stops at its exact read/write site. TRANSFER stays closed on subsequent calls. Local counter/status objects are C values rather than fabricated integer target-stack pointers.

The current startup_clock.c implements this scoped sequence; independent review found no discrepancy. [host-c.json](host-c.json) and [host-cpp.json](host-cpp.json) each record5 groups /13006 checks /0 failures; the count includes per-read provider-width checks across4096-poll cases. Tests cover the33-event ready path, distinct no-op values,4096/fresh-read counterexamples, partial-known decisions, bounded providers at both natively unbounded waits, and7 selected stop sites with HALT/TRANSFER prefixes. No original instruction execution supplies the expected result.

[sc-native-final.json](sc-native-final.json) records final independent C/C++ RV32 raw objects2608/2728 bytes,1298 allocated code/constant bytes,3 exports,5 defined relocations,0 unresolved symbols and0 allocated writable bytes. Generated native_read uses LW from the actual supplied address register; native_write uses SW. The actual source dereferences volatile uint32_t pointers and provides FULL known masks. The local constant backend table closes over those functions. The object was inspected, never executed on a host or target. This establishes compiler-generated accesses, not physical peripheral identity or measured clock readiness. Main verification additionally performs ld.lld -r on a single raw object, so its2736/2856-byte bundle length is a different artifact measure.

The initial ordinary C wrapper could clobber registers preserved by the original leaf SystemInit. That finding was corrected in the current source with an assembly-only48-byte stack shim. Independent source review confirms preservation of a0/a1/a6/a7/t0..t6/ra; normal C ABI preserves s-registers/gp/tp. It restores a2=20000 and a3=40021000, with a4/a5=(0,1) on the fresh-bit17 failure return or(8,8) after the successful switch wait. These incidental values follow original18584→1851E and18576..1857C paths. The original leaves a0/a1 at the reset's zero-end, so preserving them matters even though the external40000 consumer ABI remains unproved. The new shim/private C core add stack consumption and different instruction timing; no whole-stack or IRQ equivalence is claimed.

[host-final-c.json](host-final-c.json) and [host-final-cpp.json](host-final-cpp.json) repeat the same5/13006/0 fixture against the final shim source. Final SC source/header SHA256s are aca5befda8d65c28411423902bc07d791342606f7cd63509ea31e474b956576c /17d1b203fb8f6ab96c0da821aaa1bccd65ed93b202d26a7acb7685b526317f12. Earlier host/native receipts are retained with prior-native/startup_clock.c/.h; these were reconstructed from the already-read source text after the change and verified byte-exact against the previously compiled SHA256s, not described as a pre-change native-copy archive.

[reset-native-final.json](reset-native-final.json) independently compiles the actual target_reset.c and SC, preserving the two mret instructions and self-loop suffix. The actual reset begins with gp/sp LUI instructions and retains a JAL-x0 relocation for the external handoff. The linked relocatable bundles are3812/3932 bytes,1452 allocated bytes,4 exports and21 relocations; exactly8 final-map symbols remain unresolved, with0 writable allocated bytes and no RELAX relocations. Our reset-first order differs from the main verifier's SC-first order and its3816/3936-byte bundles through4-byte section alignment. No final executable image is linked.

## Implementable compiler and linker contract

[startup_glue.c](startup_glue.c) is an authored compile-only experiment, not a deliverable bootable image. [compile-evidence.json](compile-evidence.json) records Clang18.0.2 acceptance in C11 and C++17 with both rv32imac and explicit rv32imac_zicsr. Each startup object contains152 allocated code bytes, no writable allocated section,11 deliberately unresolved linker/function symbols and no RELAX relocations. Its first instruction initializes gp; no C prologue precedes gp/sp. The negative invalid_naked.c experiment is actually rejected with “non-ASM statement in naked function is not supported.”

Use an assembly-only naked entry until gp and a valid16-byte-aligned sp are set; normal C statements and local variables cannot precede that point. C++ must retain extern C linkage, avoid runtime constructors in this path, and stay freestanding. CSR assembly acceptance is a compiler result, not proof that the physical processor implements those CSRs.

A final linker/target provider must resolve and validate all of:

- __global_pointer$: observed fixed identity20004000; ordinary linker defaults often choose a different small-data anchor. Do not accept a default anchor without checking actual generated accesses.
- __stack_top: valid target RAM,16-byte alignment, reserved stack/interrupt room and no collision with data, zero region, runtime machine objects or resident-ROM allocations.
- __data_load/start/end and __bss_start/end:4-byte alignment, ordered/nonwrapping bounds, valid readable/writable mappings, and exact initialized-data placement. The original bss starts at data-end.
- __trap_vector: aligned base, correct vector contents/entry widths and vendor mtvec mode3 binding.
- __system_init: actual compiled implementation and a supported normal calling convention after gp/sp initialization.
- __application_entry: actual linked entry, preserved as the mepc destination; a dummy return/stub is not implementation evidence.
- __handoff: actual supported identity40000 for these images, with the external code/ROM ABI and its exception-return behavior established before use.

No linker script with invented addresses, stub application, dummy ROM or final ELF/BIN was created. These obligations are shared by a full replacement and a hybrid design; neither design can infer resident-ROM compatibility merely from this common startup sequence.

## Target RAM and native-module sizing

The observed application address span gp..sp is49152 bytes (48KiB). This is a software range, not independent proof of physical SRAM capacity or an ownership map. The Runtime zero-end leaves an arithmetic14000-byte tail to initial sp; that tail is not established as free memory because ROM/heap/IRQ/stack ownership remains unknown.

A target-compiled sizeof probe, not a64-bit host estimate, gives:

| RV32 object | Bytes |
| --- | ---: |
| da_machine / rp_machine / bt_machine |32 /112 /100|
| dr_machine / rtb_machine |168 /336|
| bl_machine / br_machine |100 /516|
| gp_machine / gr_machine |208 /812|
| gr_backend |44|
| RP scratch+dependency data and known arrays |184|
| BL advertise/MTU objects plus known masks |6|

The gr_machine already embeds its child machines; summing all machine rows would double-count them. One top-level GR812 plus backend44 plus caller RP184 and BL6 totals1046 payload bytes before aggregate/alignment padding. It excludes provider-private data, stack high-water mark, nested call frames, interrupt state and live physical target buffers. It needs no131KB tf_model. A host model containing a full logical RAM array and its knowledge sidecar cannot be transplanted into this48KiB span.

Recompiled R30 nine-component native bundles contain26428/26438 allocated file bytes in C/C++, with0 writable allocated bytes; their34000/36856-byte object-file lengths include ELF tables and relocations and are not runtime RAM costs. Those code/constant bytes normally belong in mapped executable/readonly storage. They do not prove the eventual complete replacement fits: startup/SC, missing features/providers/vector tables, final alignment, target flash reservation and OTA container/boot metadata remain outside that number.

## Boundaries

Sources and emitted-object/tool hashes are retained in the evidence. SystemInit is now understood within its exact Runtime body; BOOT SystemInit, the external40000 implementation, resident-ROM ABI, actual MCU/pin/clock assumptions, full interrupt binding, final linker ownership, application entry and OTA/image format remain unresolved. Nothing here authorizes hardware execution or establishes a flashable replacement.
