# 105c4 full-source preprocessing observation

Run on Windows with the pinned NDK 27.1.12297006 installed at the standard per-user Android SDK location:

```
python -B experiments/v4160-105c4-source-preprocess-turn/observe.py
python -B experiments/v4160-105c4-source-preprocess-turn/test_observe.py
```

The first command prints the JSON observation to stdout. Overall `passed` remains false and the exit status is 1 even when the bounded `source_preprocess_checks_passed` is true; a failed guard sets that bounded status to false. The test runs the CLI with normal Python and `-O`, testing success, hosted mode, missing header, foreign include and environment injection. Negative controls intentionally use modified inputs only inside disposable temporary directories. No old helper is run.

The formal file and baseline must be byte-identical and match the pinned SHA and curated manifest entry. The receipt, compiler and NDK resource header are SHA-pinned. The curated manifest is pinned to its independently measured local SHA-256 (`466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`) for regression detection, not external provenance. All identities are checked before parsing either JSON document; their bytes and the full sources are read before snapshots are created. For each language, the receipt's ordered compilation flags are retained, with compile/source/output/dependency operands replaced by isolated preprocessing operands. `-nostdinc` and the explicit snapshot include directory isolate headers. `-E -H -dD -MD` captures full include trace, macro definitions, line markers, and dependencies. Both include trace and dependency list must match the sole source and sole pinned header, with no duplicates or extra paths. Original input and snapshot hashes are checked after success. The compiler is invoked by absolute path; its environment is minimal, and known injection variables cause a fail-closed error. The executable is checked before and after, not OS-locked against concurrent replacement.

Clang's only requested file output is the temporary depfile; temporary source, header and compiler temporary paths are under the unique temp directory, and stdout/stderr are captured in memory. This is not an OS sandbox or a system-wide filesystem-write monitor; it cannot prove that a compromised compiler or another process wrote nowhere else. No target is compiled or executed; no hardware is accessed. A pass is **only a local full-source observation for this invocation**, not evidence of what preprocessing happened in the historical receipt.
