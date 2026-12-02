# 0x1059c formal compiler-profile experiment: mismatch

Independent review of the previous attempt (incorporated in `../v4160-1059c-shared-return-local/README.md`) correctly identifies that its standalone profile was **not formal**: it omitted fixed registers, `-mllvm -enable-machine-outliner=never`, and compiler `-mno-relax`. Its bytes cannot establish formal-profile codegen.

The verifier selects the unique manifest owner `feature-state-records`, checks its curated path `src/native/receive/feature_state_records.c` and profile `queue-consumer-a0-a5`, and passes that entry to `scripts/verify-curated-source.py` to generate ordered flags for C11 and C++17. A mutation of that owner's profile is rejected even while the separate queue-consumer entry remains unchanged. Only the variant define and compile/input/output arguments are appended; the separate original-PC link uses LLD `--no-relax`. Historical receipts selected the wrong owner, queue-consumer, but its pinned profile happens to be the same; their commands and results are unchanged. A fresh offline run with the corrected owner reproduced the results below. Clang 18.0.2 accepted the complete profile, including fixed-register flags, outliner and no-relax. Acceptance alone is not independent proof of each flag's semantics. A rejection, missing input or failed check aborts, not a fallback to a different profile.

Reference at `[0x1059c,0x105c4)` (40 bytes, firmware base assumed 0x8000):
`8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf`

Both variants, both languages, complete linked section (38 bytes):
`8345350091e98355450099e58355650081e58355850099c1014582800345a500133515008280`

All four differ, first at zero-based offset 1; comparison requires the **entire** section, not just a prefix. No replacement established. Variant 8 semantic mutant, actual ELF byte mutation and truncated ELF were rejected for each language; original section compared against itself was accepted. These are static comparator controls, not behavioral proofs. The parser additionally checks ELF/load/section placement, symbol, relocation and map ownership. See `results-pinned.txt` and `results-pinned-opt.txt`; both completed all cases with exit 1 and `passed:false` deliberately. `-O` refers to Python optimization, not a changed compiler optimization. Earlier direct-run receipts are preserved separately.

Reproduce without overwriting receipts:
```
python -B experiments/v4160-1059c-formal-profile-local/run-pinned.py
python -OB experiments/v4160-1059c-formal-profile-local/run-pinned.py
```

The wrapper pins verifier SHA-256 `3a490c69a204e704704e08bbfe5500147c35b6c7197943581a9586876f8554e8`; wrapper SHA-256 `901605a85de2032a33bef25856c72cf3314dec9d772c09260611302ad4104569` is recorded here, not self-authenticating. The verifier pins the **local** candidate copy `leaf.c`, not the prior experiment's file; it also pins formal owner, firmware, generator, manifest, clang/LLD/readelf, and compiler resource `stdint.h`, with before/after checks; concrete hashes are in the verifier. Historical receipts record the previous verifier and wrapper, not these updated pins. The tool directory is hardcoded to `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin`; there is no tool-directory option. Output includes absolute paths, including the local username and checkout path: review or redact logs before sharing. Temporary outputs use unique local directories and are removed. The linker script is generated in the temporary directory. Hash checks are snapshots: transient concurrent substitutions, tool dependencies, Python runtime, other resource headers (`stddef.h`, `limits.h` and their dependencies), environment and historical execution are not fully authenticated. No claim of hermeticity or defense against hostile concurrency.

The candidate assumes valid, aligned, live record storage and suitable C effective type/C++ lifetime. The private prototype, caller ABI, memory ownership, atomicity and target semantics remain unproved. The boundary and caller anchors are static evidence, not proof against all indirect entries. Compiler-profile reproduction and a local isolated link are not full formal source integration, whole-image proof, or hardware verification. No formal source changes, target execution, emulation, flashing or installation occurred.
