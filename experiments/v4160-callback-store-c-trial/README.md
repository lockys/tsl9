# v4.1.60 callback stores: offline integration feasibility trial

This is an experiment, not a formal receipt or completed feature. It never writes the original BIN, source, manifests, existing receipts, or device. All generated source, objects, linker scripts and ELF files live in an automatically removed system temporary directory outside the repository. No target code is executed.

## Reproduce

On the recorded Windows NDK installation, from the repository root:

```
python -B experiments/v4160-callback-store-c-trial/trial.py
python -B experiments/v4160-callback-store-c-trial/test_trial.py
python -B -O experiments/v4160-callback-store-c-trial/test_trial.py
```

The test runs **real compilation and linking** under both normal and optimized Python; checks use explicit exceptions, not assertions stripped by `-O`. It checks the original source SHA-256 and rejects a modified in-memory copy. The script pins source, decoded BIN, clang and linker hashes. It reads the actual `callback-table`/`ring-bank` C11 and C++17 flags from `src/source-build-manifest.json`, with no profile relaxation. It compiles the complete original owner, the trial, and a separate negative-control owner. All 20 executable block sections, eight explicit relocation records, contiguous original block sizes, and a no-relax linked owner at 0x901a are checked against the fixed BIN slice 0x101a..0x1124 (VA base 0x8000). Candidate section bytes and all relocations are compared to the original; the linked candidate is compared to the whole BIN slice. A candidate compilation failure counts as the observed rejection only when its sole error is the exact reserved-stack-pointer diagnostic at the generated `0x90e0` function declaration and the diagnostic includes that declaration. Any other compiler error aborts the experiment. If compilation succeeds, section, relocation, linked-layout and BIN differences determine acceptance without assuming an outcome. The compilable mutant must retain all other section bytes and relocations, and replace `23 a4 04 00` at section offset `0x22` with `88 c4`; its linked store and first changed branch byte are also checked. Tests inject wrong messages, locations, functions and additional errors. Exit success means the experiment and negative controls ran, not that the candidate passed.

## Observed result on recorded toolchain

Both C11 and C++17: original 20 blocks and eight relocations pass, and the complete linked 266 bytes equal the BIN. The C trial is **rejected at actual compilation**: `Stack pointer required, but has been reserved` in `tsl9_callback_table_block_90e0`. Thus there is no trial object or relocation/byte comparison to report, and no proof of register preservation or runtime ordering. The separate negative control replaces the second original `sw zero, 8(s1)` with `sw a0, 8(s1)`; it compiles, and both modes reject it through changed block bytes and linked BIN bytes, despite unchanged relocation records. Its first changed block byte is offset 0x22, and its first changed linked byte is owner offset 0xaf; instruction compression shifts subsequent bytes. Full differences print at runtime.

The candidate binds `s1` to a register variable using an empty output asm with a memory clobber, performs two ordered volatile 32-bit zero stores at offsets 4 and 8, and then uses the existing `LIVE` barrier for the A-register ports. The compiler's failure shows this particular expression is not viable under the unchanged profile; it does **not** prove every C expression impossible. Volatile sequencing and compiler barriers alone do not establish device-level ordering or ABI correctness. Original SP/S-register semantics, firmware execution, peripheral behaviour, and hardware are not tested.
