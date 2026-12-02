# Local compile header closure observation

This isolated offline experiment compiles the pinned owner, the owner with the single 105c4 block removed, and the pinned leaf, using both manifest C and C++ profiles. Each actual compile emits its own `-MD -MF` depfile in a unique temporary workspace. The complete parsed dependency set must be exactly the source snapshot plus the pinned Clang resource `stdint.h` for owner and split, or exactly the source snapshot for leaf. The include search is restricted with `-nostdinc` and, for owner and split, `-isystem` pointing to the pinned resource directory. These and the diagnostic dependency flags **differ from the formal profile**. `-MD` includes system headers in the dependency rule, and `-MF` chooses its temporary output file; neither is a formal-profile flag. The leaf also receives a diagnostic `-Dleaf=...` rename. The parser rejects ambiguous Windows backslash/Make-escape combinations (including doubled backslashes). Compiler path arguments are normalized to forward slashes before invocation, including in the deliberately space-containing workspace, so Clang emits unambiguous escaped-space depfiles. The integration test checks this with the actual pinned Windows Clang.

The report contains each actual argv, working directory, restricted environment, exit code, and captured stdout, stderr and available depfile bytes as base64. A depfile read failure is recorded separately and does not replace a compiler or post-pin failure. The report is printed to stdout, including on failure; the program does not save a receipt. Any independently saved receipt is evidence only of the particular run it records; this README does not assert an unseen run history. If saving a receipt, create a new unique file using exclusive creation (`open(path, 'x')`); do not use shell redirection to an existing receipt. Temporary paths in the report are removed after the run.

The tests below run on any supported Python host; the real pinned-Clang integration test runs only on Windows when that compiler exists, and otherwise is skipped:

```
python experiments/v4160-105c4-header-closure-local/test_review.py
python -O experiments/v4160-105c4-header-closure-local/test_review.py
```

The following diagnostic compilations require Windows and the pinned existing compiler; they are separate from the tests and their output is not automatically saved:

```
python experiments/v4160-105c4-header-closure-local/run.py
python -O experiments/v4160-105c4-header-closure-local/run.py
```

Pre/post hashes guard the original inputs, compiler, resource header, and generated source snapshots. This is not an atomic snapshot: a file can change after a pre-hash and be restored before the post-hash, so these checks cannot exclude transient changes during compilation. Pin checks enumerate mismatched and unreadable paths. A primary failure remains in `error` even if the final pin checks or temporary cleanup fail; those failures are separately recorded in `post_pin_errors` and `cleanup_error`. A cleanup failure alone also fails the run. The dependency report only covers preprocessing inputs, not compiler DLLs, runtime or tool provenance. It does not establish historical receipt identity, target ABI, or full BIN equivalence. No firmware is installed, executed, emulated or flashed; generated objects are not executed.
