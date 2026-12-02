# 0x105c4 formal split/link: blocked preflight

This is **not** the requested fresh split/link comparison. It stops before compilation because the dependency closure required by the task is unpinned. The owner includes Clang's `stdint.h`, which has a conditional `include_next`; historical depfiles do not establish formal-profile predefined macros, include search paths, or the actual transitive header closure. The compiler/linker loaded dependencies and execution environment also lack a complete pin. See `experiments/v4160-105c4-split-build-turn/README.md` for the prior prerequisite analysis. No formal guard was changed.

The intended candidate is `experiments/v4160-105c4-formal-transform-proof/leaf.c`, SHA-256 `f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead`, with its existing provider symbol. It is **not** `experiments/v4160-new-leaf-turn/leaf.c`, SHA-256 `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`. The latter was used in previous formal-profile work. Owner SHA-256 is `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`. These local identity pins do not establish provenance or ABI.

`preflight.py` checks those identities and the existing build manifest, reports the missing closure and always exits 1 with `passed=false`. Checks are sequential, not atomic. It does not execute a compiler or linker. Until closure is independently established, there are no fresh split objects, symbol ownership or relocation checks, unaffected-section comparison, original-address link, or missing-leaf/changed-predicate link negatives. There is no complete BIN, runtime, or ABI claim.

Run from the repository root:

```
python -B experiments/v4160-105c4-formal-split-link-next/preflight.py
python -OB experiments/v4160-105c4-formal-split-link-next/preflight.py
python -B experiments/v4160-105c4-formal-split-link-next/test_preflight.py
python -OB experiments/v4160-105c4-formal-split-link-next/test_preflight.py
```

Both preflight modes reported all four identity checks matched and exited 1 as designed. Both test modes passed two tests; the tests cover fail-closed reporting and missing/changed input identities, not the unperformed comparison. Tests use unique temporary directories. No firmware execution, emulation, flashing, installation, or receipt overwrite was performed.
