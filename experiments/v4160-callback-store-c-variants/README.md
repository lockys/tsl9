# v4.1.60 callback store C variants — offline experiment

No formal source, original BIN, manifest or existing receipt is modified; no device is contacted and no target code is executed. Generated C, objects, linker scripts and ELFs are in automatically deleted system temporary directories outside this repository. This experiment imports the previous `v4160-callback-store-c-trial/trial.py` and runs its full pinned-input baseline and real store-mutant control first; that dependency is read only.

## Reproduce

On the recorded Windows NDK installation, from the repository root:

```
python -B experiments/v4160-callback-store-c-variants/variants.py
python -B experiments/v4160-callback-store-c-variants/test_variants.py
python -B -O experiments/v4160-callback-store-c-variants/test_variants.py
```

Both test invocations execute actual builds under normal and `-O` Python. Checks use explicit exceptions or unittest methods. Output includes full compiler diagnostics. Exit success means the experiment ran, not that a variant was accepted. The previous trial verifies source, BIN, clang and linker hashes; reads the original `callback-table`/`ring-bank` manifest C11 and C++17 flags; checks all 20 baseline owner sections, eight explicit relocations, fixed block sizes and no-relax in-place link against all 266 BIN bytes. Its compilable negative changes the second store and must be rejected for its precise changed bytes and linked image, despite identical relocations.

Each variant is independently compiled from a copy of the whole owner under those same flags. On successful compilation, executable ELF section inventories and bytes (including any helper), all parsed relocations, no-undefined/no-relax in-place link layout and the entire 266-byte BIN slice are compared to the same-session original. A link failure is reported, not accepted. Unit controls mutate section bytes, add a helper section, mutate relocations, linked bytes and layout; diagnostic controls inject wrong location, function, message, misplaced declaration and extra errors. Each failed variant must match its exact expected error list and the declaration excerpt immediately following the first diagnostic; the helper requires both reserved-RA and reserved-SP errors. Any other compiler failure aborts, and an injected unexpected compiler failure tests that path. The successful-object path is exercised with real builds of an original-source surrogate (ACCEPT) and the known changed-store mutant (REJECT) in both languages: tests check their section, relocation, link and BIN results, not just compilation.

## Observed actual builds

All five variants failed actual compilation with both C11 and C++17; none produced a candidate ELF, so no candidate section, relocation or linked-byte equality is claimed. Paths below are the temporary generated source paths; line/column and messages are exact for these generated copies:

| Variant | C11 | C++17 |
|---|---|---|
| `single-first`: C store +4, original asm store +8 | `single-first.c:218:13: error: Stack pointer required, but has been reserved.` | same |
| `single-second`: original asm store +4, C store +8 | `single-second.c:218:13: error: Stack pointer required, but has been reserved.` | same |
| `pointer-index`: volatile `uint32_t *`, indices 1 and 2 | `pointer-index.c:218:13: error: Stack pointer required, but has been reserved.` | same |
| `byte-pointer`: volatile byte pointer, cast each offset | `byte-pointer.c:218:13: error: Stack pointer required, but has been reserved.` | same |
| `helper-call`: noinline used pure-C helper containing both stores | `helper-call.c:223:13: error: Return address register required, but has been reserved.` **and** `helper-call.c:223:13: error: Stack pointer required, but has been reserved.` | same two errors |

All errors point at `REGION void tsl9_callback_table_block_90e0(void)`; helper insertion shifts its line. The helper is pure C, but its caller still obtains the fixed-register input via the existing style of empty asm; the experiment does not claim the entire naked block is pure C. The extra return-address error is real evidence of the call's impact and is checked together with the SP error as the helper's distinct expected diagnostic. No call was successfully generated, so call ABI, register preservation and runtime effects remain unverified. Volatile and compiler barriers do not establish device ordering. These failures do not prove that other C forms are impossible.
