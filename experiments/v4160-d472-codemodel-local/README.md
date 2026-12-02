# D472 code-model A/B: bounded offline experiment

This compiles the **same unmodified** `../v4160-d472-pic-pure-c-turn7/leaf.c` in C11 and C++17. A uses exactly the pinned manifest's `state-leaf-reads` / `queue-consumer-a0-a5` flags. B appends **only** `-mcmodel=medany -fno-pic` to those flags. B therefore **changes the formal profile**; it is not evidence that the formal profile produces the same bytes. Both compile only the isolated candidate, not the formal translation unit.

The probe validates the ELF32 RISC-V ET_REL section and leaf symbol and requires exactly two RELA entries with the expected type, offset, symbol and addend. A has `R_RISCV_HI20` at 0 and `R_RISCV_LO12_I` at 4, both against undefined hidden `witness` + 0. B has `R_RISCV_PCREL_HI20` at 0 against `witness` + 0 and `R_RISCV_PCREL_LO12_I` at 4 against the local `.Lpcrel_hi0` + 0; that anchor must be in `.leaf` at offset 0. The ET_REL symbol table's `sh_info` must correctly partition local and nonlocal bindings. If `.leaf` mapping symbols are present, they must identify code from the start of the section; data and malformed markers are rejected. Unexpected relocations, targets, symbol identities, or malformed bounds fail closed.

Each object is separately linked with `--no-relax` at `.leaf = 0xd472`, first with the **artificial absolute linker symbol** `witness = 0x2000bf62`, then `0x2000bf64`. The full linked section and global function symbol are validated; a separately pinned prior validator also checks linked placement and mapping. The comparison reference is independently taken from the pinned decoded firmware image, base assumed `0x8000`, range `[0xd472,0xd47c)`, not derived from either output.

## Observed local result

Both languages agree. These are complete linked section bytes; `result.json` is a historical run, not an input to the tests.

| case | nominal | witness +2 | nominal equals reference |
|---|---|---|---|
| A formal flags | `37c50020035525f68280` | `37c50020035545f68280` | no |
| B changed flags | `17f5ff1f035505af8280` | `17f5ff1f035525af8280` | yes |
| reference | `17f5ff1f035505af8280` | — | — |

This is a local byte observation, **not** establishment of the real witness, RAM ownership, C object lifetime/effective type, volatility, calling convention, ABI, callers, full-image equivalence, or runtime behavior. In particular the nominal witness is an experimental assignment, not provenance. It does not establish that B is an acceptable formal build change.

## Replay

```
python -B experiments/v4160-d472-codemodel-local/probe.py
python -B experiments/v4160-d472-codemodel-local/test_probe.py
python -O -B experiments/v4160-d472-codemodel-local/test_probe.py
```

The probe intentionally returns exit 2 and `INCOMPLETE_FAIL_CLOSED`, `passed: false` even after successful local comparisons; caught exceptions return exit 1 and `ERROR_FAIL_CLOSED`. The `error_type` class name is diagnostic text, not a unique or stable error code; exceptions outside the handler and output failures may bypass JSON reporting. The tests cover fresh A/B builds and results, profile and pinned-input identity changes, missing tools, wrong variant, mutations of both relocation records including valid-but-wrong symbol indices and offsets, symbol-table partitions and mapping markers, linked section/symbol placement and RX segment mapping, malformed ELF and truncation. They exercise temporary-source changes before and immediately after compilation and after the final link. The direct compiler tests use pinned manifest and candidate snapshots, resolved executable paths and a restricted environment. These checks are not atomic and cannot rule out transient changes between checks. A process interruption is not a successful result.

Inputs, candidate, prior validator, decoded reference, Clang and LLD executables are SHA-256 pinned in the probe and rechecked after use. `TSL9_NDK_BIN` can override the default Windows Android NDK tool directory, but executable hashes must match. Tool versions and all profile flags, relocation records, bytes and symbol details are recorded in the JSON. The pinned previous verifier is executed as Python code only to reuse its ELF validator; review it before running. Hashes establish identity, not trust. Tool dependencies and resource headers are not pinned; checks are not atomic against races. ELF validation is bounded, not a full semantic ELF proof. Temporary compiler outputs are removed. No installation, target execution, emulation or flashing occurs. The scripts make no explicit network requests but do not enforce network isolation.
