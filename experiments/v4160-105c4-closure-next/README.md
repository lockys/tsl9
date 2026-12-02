# 105c4 compile dependency closure — offline research

Reuses `../v4160-105c4-real-object-contract-next/compare_actual.py`'s pinned helper and `../v4160-105c4-header-closure-local/run.py`'s strict Make depfile parser. The helper's prior pins cover owner, leaf, manifest, BIN and compiler; the resource `stdint.h` pin is independently carried over from the earlier closure experiment. Observed hashes are not used as trust pins. These local pins do not prove tool provenance. Scripts themselves and their Python runtime are trusted locally.

For C and C++, original, split and leaf are compiled in disposable temporary directories using the manifest profile and the same leaf rename/`-nostdinc` flags as `compare_actual.py`. Actual compilation adds `-MD -MF` to obtain the real system-inclusive depfile; preflight uses `-M -MF -MT`. These dependency flags are diagnostic additions, not part of the formal profile. The report prints redacted actual argument vectors, source paths and hashes, depfile hash, compiler hash and dependency paths/hashes; `${TEMP}` denotes the temporary workspace and `${CLANG_RESOURCE}` the compiler resource include directory. Paths outside the generated source and the explicitly pinned resource `stdint.h` are rejected, including symlink escapes. No environment or stderr is published.

Resolved source must remain under the temporary workspace and resolved header under the pinned compiler installation root; the resolved paths must also match the permitted dependency set. The pre-existing object is removed before compilation; success requires a freshly created ELF32 little-endian RISC-V relocatable with a bounded section table. This is a structural check, not full ELF validation or proof of object contents. Preflight discovers the candidate closure, hashes it before compiling, then the compile depfile must match and all dependencies and pins must hash identically afterwards. Missing depfiles, missing inputs, changed hashes or unexpected dependencies fail closed. Path checks and compiler reads are not atomic: concurrent symlink/junction swaps or transient change-and-restore remain possible; this is not a sandbox against an adversarial local process. Preflight and compile are separate processes, so exact read times cannot be established. Depfiles only cover preprocessing inputs, not DLLs or full compiler/environment provenance. The report is run-specific observation, not historical identity, ABI, link, image or overall equivalence. No device connection or execution of generated objects.

On this Windows host the real six-case run succeeded: owner and split each listed their temporary source and resource `stdint.h`; leaf listed its temporary source alone. Both ordinary and `-O` tests passed including real compiler invocations. Re-run without saving sensitive local paths:

```
python -B experiments/v4160-105c4-closure-next/closure.py
python -B experiments/v4160-105c4-closure-next/test_closure.py
python -B -O experiments/v4160-105c4-closure-next/test_closure.py
```

An unavailable compiler or failure to generate/read a depfile returns `INCOMPLETE_FAIL_CLOSED`, not a closure claim. Output is not saved automatically.
