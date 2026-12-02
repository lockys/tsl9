# Entry 0x9124: fresh source execution comparison

Run offline from the repository root:

```text
python experiments/v4160-105c4-closure-next/test_entry9124_source_execution.py
python -O experiments/v4160-105c4-closure-next/test_entry9124_source_execution.py
```

`--ndk-bin PATH` selects the pinned Android NDK LLVM bin directory. The test pins the formal source, compiler, linker, stdint header and 76,800-byte reference image by SHA-256. It compiles the actual `src/native/receive/scheduler.c` afresh as C11 and C++17 for RV32IMAC, with no reused object; it links each at its original addresses. Explicit checks (also active under `-O`) validate object section/symbol placement, linked ELF placement, and every byte of `[0x9124, 0x9250)` against the fixed reference. The reference window SHA-256 is `45dd01a76fedc4bd8d01fdb7ff005f410166a68f171d52420d19da2cbba2e992`.

For each language, the extracted section is overlaid in memory on the pinned original image, preserving all other ROM. After the byte guard, the overlay and original BIN are byte-identical; running both through the same interpreter cannot provide independent behavioral evidence. The existing `entry9124_probe` interpreter runs both images for every matching and empty slot, full table, stack/table alias, gp/table alias, gp/ROM read and ROM-write rejection, with and without following the initial scan. Entire returned structures are compared, including registers, memory, events and instruction trace; errors are compared too. Explicit case-specific checks also verify stop positions, selected slots, state and events. Execution stops before the provider JALR is executed; it does not execute the provider.

For each language, an actual linked ELF section byte is mutated and re-extracted, and a separate temporary source copy with a changed branch condition is freshly compiled and linked. The 300-byte reference guard must reject both; the formal source is never modified.

This is an exact-byte and same-interpreter regression, not independent semantic, ABI, or hardware validation. The formal source contains assembly; identical interpreter results are not independent evidence of correct real-device behavior. No device is accessed and no firmware or source file is modified.
