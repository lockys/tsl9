# R36 Runtime entry, main and initialization chain
1. Preserve R35 and six overwritten-file backups. Independently verify entry/main/EXTI/CAN consumers and init/clock/update/memory coverage.
2. RED: six deliberately wrong MRET bodies must fail the native raw-byte/relocation verifier. Freeze the fixture.
3. Implement all six actual RV32 C/C++ bodies (226 instructions/668B). Preserve 29 direct calls including 3 compressed C.JAL and one rd0 tail; use the shared CAN slot PC pair.
4. Define the true __tsl9_runtime_entry instead of the previous unknown runtime-entry symbol. Keep 22 actual init/feature callees explicit undefined functions; no dummy bodies or model-ABI substitution.
5. Verify native C/C++ unit and seven-component platform, preserve old80 function bodies, prove data/BSS coverage only as original-memory evidence, then guarded publication and destination verification.

No original execution/emulation, network/hardware/install/flash. Original gp+64 table and gp+112 clock remain data-layout obligations. Native entry expands a previously opaque whole-program dependency; more named UND does not mean failed progress or complete functionality. Physical MCU/ROM/SRAM/IRQ/stack/OTA and the V4.1.60 mismatch remain unresolved; excluded secret words/13E6A body stay excluded.

