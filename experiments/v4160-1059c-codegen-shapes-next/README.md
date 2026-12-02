# 0x1059c: standard-C source-shape search, fail closed

Six short-circuit forms (De Morgan, accumulated booleans, grouped exits, positive condition, conditional operators, nested conditions) preserve the ordered volatile accesses: tag, a, b, c, end, stopping at the first nonzero value. Variant 8 is a deliberately wrong final predicate. No inline assembly or injected bytes. This is an isolated local experiment derived from the corrected `../v4160-1059c-formal-profile-local/verify.py` and `../v4160-next-c-leaf-turn4/leaf.c`, not a formal source integration.

Under both C11 and C++17 all six produced the same complete 38-byte section at 0x1059c:

`8345350091e98355450099e58355650081e58355850099c1014582800345a500133515008280`

Reference 40 bytes `[0x1059c,0x105c4)`:

`8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf`

All 12 differ, first zero-based offset 1. There is no matching replacement. Verifier deliberately exits 1 and reports `passed:false`. Both normal and Python `-O` runs completed; `-O` is Python optimization, not compiler optimization. Receipts are uniquely named and contain exact commands, the verifier's reported results, and absolute local paths. Successful compiler and linker stdout/stderr are captured but not retained; the receipts therefore do not contain all command outputs.

Compiler profile is the generator's ordered flags for unique owner `feature-state-records`, curated path `src/native/receive/feature_state_records.c`, profile `queue-consumer-a0-a5`: `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -Oz -mllvm -enable-machine-outliner=never -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -mno-relax -ffunction-sections -fdata-sections -Wall -Wextra -Werror`, followed by `-x c -std=c11` or `-x c++ -std=c++17 -fno-exceptions`, then `-ffixed-x1` through `-ffixed-x9` and `-ffixed-x16` through `-ffixed-x31`. Only variant and compile/input/output arguments are appended. LLD uses `--no-relax`; its generated linker script places `.leaf` at 0x1059c. Flag acceptance does not independently prove compiler flag semantics.

The verifier pins the candidate, manifest, generator, owner source, reference, clang, LLD, llvm-readelf and all resource include files listed in pinned `headers.json`, before and after; exact hashes are in `verify.py` and `headers.json`. `run.py` pins verifier SHA-256 `57973b6dc99e54280a53745d21aa5c4d9562e494d33573fbea0542847a4cc108`. These snapshot checks do not authenticate Python, the tools' dynamic dependencies, environment, transient concurrent substitution, or the historical toolchain. No hermeticity claim. `make_headers.py` documents manifest creation and refuses overwriting it.

ELF validation includes section and load placement, symbols, object relocations and linker map. Controls reject wrong owner profile, compiled semantic mutant, mutated ELF bytes and truncated ELF; self-comparison succeeds. Owner uniqueness/profile unit tests pass under normal and optimized Python. Static comparison controls do not prove behavior.

The candidate presumes valid aligned live record storage, correct C effective type or C++ object lifetime and field layout, and permitted volatile accesses. The private prototype, real caller ABI, atomicity and target semantics are not established. Even matching bytes would not prove integration or ABI. No target execution, emulation, flashing or installation occurred.

Reproduce (each run creates a unique receipt; verifier exit 1 is expected):

```
python -B experiments/v4160-1059c-codegen-shapes-next/test_profile.py
python -OB experiments/v4160-1059c-codegen-shapes-next/test_profile.py
python -B experiments/v4160-1059c-codegen-shapes-next/run.py
python -OB experiments/v4160-1059c-codegen-shapes-next/run.py
```
