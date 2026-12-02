# Eight-leaf local rebuild, bounded evidence

The saved seven-leaf tree was used to prepare and build a fresh eight-leaf tree offline, in a new direct child of `experiments/v4160-eight-leaf-aggregate/`:

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$llvm = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
& $py -B experiments/v4160-eight-leaf-aggregate/build_attempt.py --tool-dir $llvm --out experiments/v4160-eight-leaf-aggregate/run-rebuild-20261115-worker-01
& $py -I -B experiments/v4160-10408-aggregate-audit/audit_saved.py --eight experiments/v4160-eight-leaf-aggregate/run-rebuild-20261115-worker-01 --seven experiments/v4160-seven-leaf-aggregate/run-normal
```

The build wrapper deliberately exited 1 and its `failure.json` reports `passed: false`, `stage: build completed`, and inner build exit 0. The bounded audit exited 0 for C and C++ at both unplaced and candidate-aliases stages. Fresh object SHA-256 values matched the four existing pins in `experiments/v4160-10408-aggregate-audit/diagnostic_compact_fresh.py`:

| Object | SHA-256 |
|---|---|
| candidate-aliases-c | `b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8` |
| candidate-aliases-cpp | `ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f` |
| unplaced-c | `4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5` |
| unplaced-cpp | `60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c` |

Tool binary SHA-256 at observation: `clang.exe` `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`; `ld.lld.exe` `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`; `llvm-objcopy.exe` `e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469`.

This reproduces the pinned bytes from the **saved local input** using the observed local tools. It does not independently authenticate the input tree, establish historical provenance, cover all dependencies or ELF metadata, or prove device behavior, flashability, full source recovery or ABI. The fresh build directory is local experimental output and is not part of this note's commit; the documented output directory must be replaced with a new, nonexistent direct child for another run. The combined diagnostic was subsequently run against this fresh output with `--eight-run` in normal and `-O` modes: C/C++ selected-byte differences were zero and its bounded checks ran, followed by the intentional fail-closed exit. The verifier now copies hash-checked bytes into temporary snapshots and checks the snapshots after use. The snapshots are not OS-enforced immutable; concurrent mutation and restoration, and changes to other dependencies, remain outside this check.
