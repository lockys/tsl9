# 0x105c4 formal owner delta — INCOMPLETE

No fresh object comparison or original-PC link is established. Stop before compiling: the exact formal-profile transitive header closure, compiler predefined macros and include search paths are not pinned. The formal owner includes `<stdint.h>`; the pinned Clang resource header contains a conditional `#include_next <stdint.h>`. Historical depfiles are not sufficient to prove the actual formal-profile closure. Compiler/linker loaded dependencies and environment are also not fully pinned. Restricting includes or adding dependency-generation flags would be a different profile, not evidence for the exact formal flags.

## Actual preflight in this investigation

From the repository root, `python -B experiments/v4160-105c4-formal-split-link-next/preflight.py` and the `python -OB` variant each exited 1, reporting `BLOCKED_UNPINNED_DEPENDENCIES`, all four identity checks matching, and no compiler/linker execution. The matched SHA-256 values were:

- formal owner `src/native/receive/feature_state_records.c`: `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`;
- intended ordinary C candidate `experiments/v4160-105c4-formal-transform-proof/leaf.c`: `f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead`;
- distinct historical candidate `experiments/v4160-new-leaf-turn/leaf.c`: `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`;
- `src/source-build-manifest.json`: `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`.

`python -B experiments/v4160-105c4-split-build-turn/check.py` also exited 1, with local checks passing and the same closure blocker. It matched the existing Clang SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`, LLD SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`, and resource header SHA-256 `7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`. These sequential local checks are not an atomic immutable snapshot or authentication of tool provenance. See that script's output and `experiments/v4160-105c4-header-closure-turn/README.md` for the detailed prerequisite scope.

`test_preflight.py` passed two tests in each of normal and `-O` Python. These test only preflight identity/failure reporting; they are **not** the requested section, missing/duplicate leaf, relocation, or header mutation controls for an object comparator. Those controls and both normal/`-O` comparator runs remain unimplemented.

## Scope and remaining gate

A valid next comparison must compile a fresh original owner and split owner plus the pinned pure C leaf under the manifest's exact formal flags, with a justified, pinned complete input closure and tool environment. Use the existing bounded ELF reader to derive section, symbol, relocation and addrsig identities independently per object through their actual links, not raw indices; reject unsupported cases and `sh_link=0` rather than guessing. Compare all non-target content and metadata and explain only explicitly scoped target deltas. Where real symbols and dependencies are available, compare leaf and caller sections linked at original PCs without synthetic providers. Add the specified actual-checker mutation controls, including header changes, in both Python modes.

Prior `experiments/v4160-105c4-addrsig-next-step/README.md` reports `ld.lld -r` outputs with addrsig `sh_link=0` and unresolved symbols in strict full-owner final links. Those are historical observations, not fresh results here, and cannot be used as valid symbol identities or as a relaxed link. No provider substitution, guard relaxation, target execution, emulation, installation or flashing was performed in this investigation. ABI and complete BIN equivalence remain unproven.
