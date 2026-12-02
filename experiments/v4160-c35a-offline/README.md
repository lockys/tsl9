# C35A offline pure-C source-form probe

**INCOMPLETE / NOT INTEGRATED.** This experiment does not modify the source, firmware, manifests or build, and does not contact a device. `probe.py` is a diagnostic, not an integration gate: exit 0 means the experiment ran, not that a matching candidate exists.

The script pins the full original BIN SHA-256 to `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, checks the original source/manifest identity and compiler/linker hashes, and reads the original `[0xc35a,0xc364)` bytes `17050020034585bb8280`. It uses the unchanged manifest `queue-consumer-a0-a5` profile in both C11 and C++17. Each generated pure-C getter is separately compiled and linked at 0xc35a with `--no-relax` and `flag = 0x2000bf12`. Reports contain the generated source, object symbol table and relocations, linked symbols, undefined symbols, full section bytes, and full-length comparison. The bounded ELF parser is the hash-pinned existing `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py`.

## Observed result

All eight forms in each language compile and link, return the expected data address and have the expected function symbol, but **none match the original 10 bytes**. All 16 yielded `37c50020034525f18280`: LUI + LBU + RET rather than original AUIPC + LBU + RET. Scalar/array/offset symbolic forms carry R_RISCV_HI20 (26) and R_RISCV_LO12_I (27) relocations; literal-pointer forms have none. Volatile and nonvolatile generated identical bytes here; that does not make their C semantics equivalent. A fixed integer pointer is a target-specific assumption, not portable evidence of a live RAM object.

For both languages, the actual existing owner and actual `callback_flow.c` caller are separately compiled under the same profile and linked with section GC at original addresses. The 16-byte caller block exactly matches original BIN; the JAL at 0x13484 targets 0xc35a and sets ra to 0x13488. The leaf loads a zero-extended byte into a0 and returns through ra. The existing owner is a private `void`/`noreturn` inline-assembly port, whereas the experimental leaf has a conventional byte-returning C signature; bytes and this caller observation alone do not establish a safe source-level ABI substitution, all callers, ownership or integration. Other source references include 0x15c64 and 0xe116, not tested here.

Negative controls: the linked actual owner is first a positive control through the very same ELF checker as every candidate (symbol, complete bytes, data target and undefined symbols). Independent in-memory copies of that actual ELF mutate either the leaf instruction byte or the actual function name in its string table; each copy is reparsed by the pinned ELF reader, and the same checker must change from true to false. The byte mutation preserves symbol identity; the symbol mutation preserves bytes. This positive control is the existing inline-assembly owner, **not** a pure-C match. The symbolic form is separately relinked with the wrong data address; hard-coded literals do not depend on linker assignment. A mutated full BIN is also rejected by its pinned SHA. These controls are not runtime execution. No PIC diagnostic is claimed.

Both owner and caller source hashes are independently pinned in the probe and checked against both manifests, including origin identity and no replacements; both unit profiles are checked in both manifests. Synchronously modifying the caller and both manifest entries cannot bypass its independent pin. Compiler and linker SHA-256 are pinned by the hash-pinned existing spec, independently of the tool path or executable filename.

Compiler/linker subprocesses use an environment with include-search variables removed (including CPATH, C_INCLUDE_PATH, CPLUS_INCLUDE_PATH, INCLUDE and SDKROOT), plus compiler override/search variables listed in `ENV_REMOVE`. For each language a separate `-E -H` witness with the formal profile and sanitized environment checks the direct selected `<stdint.h>` against the existing spec's `stdint_sha256`. This confirms only the witness's selection; it does **not** establish which header every separate compile actually opened, nor prove the complete toolchain, compiler dependencies or environment trustworthy. The probe fails closed if the witness cannot identify a single header or its hash differs. The existing spec is not changed.

On any compile or link error the probe exits nonzero with `INCOMPLETE`, emits no matching-case conclusion, and discards compiler/linker diagnostics to avoid absolute-path leakage. Unexpected errors are likewise redacted.

## Reproduce

Use the Python path recorded in the local reverse tool index, e.g.:

```text
python experiments/v4160-c35a-offline/probe.py --clang <clang-path> --ld <ld.lld-path>
python -O experiments/v4160-c35a-offline/probe.py --clang <clang-path> --ld <ld.lld-path>
python -B experiments/v4160-c35a-offline/test_probe.py
```

Tool arguments are optional and default to the indexed local NDK paths; alternate paths must contain the same pinned executables. `normal.json` and `optimized.json` retain the two runs; tests rerun both and check results, real ELF mutations, compiler/linker failure handling, pinned CLI paths, synchronized caller/manifest tampering, hostile include environment, header hash mismatch and equivalence with Python optimization enabled. Compiler temporaries live in an automatically removed temporary directory; there is no target execution. Results are limited to these explicitly enumerated forms and pinned toolchain/profile.
