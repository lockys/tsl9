# 0x10402 owner split — conditional diagnostic, not integration

**Overall fail-closed:** `probe.py` always returns exit 1 and `passed: false`. `checks_passed: true` only denotes the bounded checks below. This does not approve a source change, ABI, full image, or runtime behavior. No target was executed, emulated, or flashed; no formal source, manifest, profile, guard, previous receipt, or prior experiment was modified.

## Experiment and evidence

`snapshot/` copies the pinned current owner, actual caller, manifests, layout, candidate and reference BIN; it also captures the two prior proof/parser scripts. The probe checks their established hashes, actual formal files against snapshots, and the reference hash, then rereads inputs. Clang, LLD and readelf executables are **not copied**; their exact paths, versions and SHA-256 are recorded and pinned in the probe. No installation. These are local drift pins, not provenance or external authentication. Filesystem, Python, tools, libraries and absence of concurrent mutation are trusted; rereads are not an atomic snapshot.

The owner-minus-definition is derived only in a disposable directory by the prior proposal's exact unique block/adjacency checks and replacement of 187 bytes with a 44-byte declaration, leaving all other source bytes intact; derived SHA-256 `50c9880d57ad1d679c2a2a9a3c586149c772f3e0e59771b94e2510242a1b4a83`. The candidate is the unmodified pure-C `snapshot/leaf.c`, not opaque instruction bytes. Both complete units compile separately as C11 and C++17; the original owner is compiled separately for the duplicate negative. Link uses section garbage collection, so it does **not** prove remaining owner sections or their dependencies integrate. The selected linked `.leaf` section, ELF mapping and symbol bounds are checked using the captured prior parser; gp and witness symbol values are checked. Two-unit links use linker-defined assumed gp `0x20004000` and witness `0x20004050`, leaf at `0x10402`.

Both languages produce the **full** reference leaf `03d501058280`. Witness +2 gives `03d521058280`, gp +2 gives `03d5e1048280`; missing witness and duplicate original owner produce the expected linker errors. This is a diagnostic match conditional on both addresses and relaxation; equal displacement alone cannot establish absolute addresses, live GP, RAM ownership, alignment, or accessibility. The actual 0x10470 caller belongs to `record_field_transitions.c`, not this owner: its pinned source relocation anchor and reference `eff03ff9` JAL to 0x10402 were checked, but no caller unit or layout alias was linked or compared. Caller-negative/link and full owner section/relocation equivalence remain untested.

## Profile distinction

The actual owner uses manifest profile `queue-consumer-a0-a5`: exact C and C++ argument arrays are in `snapshot/src/source-build-manifest.json`; notably `-mno-relax`, fixed registers including x3, and additional warnings/flags. **This experiment does not build under that formal profile.** Its compile options are in `probe.py`: `--target=riscv32-unknown-elf`, `-march=rv32imac_zicsr`, `-mabi=ilp32`, `-Oz`, freestanding, no stack protector, no PIC, function/data sections, with compiler relaxation default (no `-mno-relax`). Its diagnostic LLD explicitly uses `--relax --relax-gp --gc-sections`. Hence the matching bytes are not evidence that the formal `-mno-relax` profile yields a match. No flags or manifests were changed.

Prior `v4160-10402-formal-guard-delta/README.md` identifies exact curated mapping, build inventory, source hash and guard-policy blockers; `v4160-10402-formal-generator-guard-survey/README.md` explicitly marks its generator survey incomplete/unapproved. `v4160-10408-split-proof/README.md` describes more extensive owner object comparisons that this experiment does not perform. These documents were inspected, not rerun or adopted as approval. Witness provenance/placement, aggregate alias, guard acceptance, complete split object differences and formal build remain unresolved.

## Reproduction

From repository root, Windows Python and the pinned NDK paths in the probe are required:

```
python -B experiments/v4160-10402-owner-split-feasibility-next/probe.py
python -O -B experiments/v4160-10402-owner-split-feasibility-next/probe.py
python -B experiments/v4160-10402-owner-split-feasibility-next/test_probe.py
python -O -B experiments/v4160-10402-owner-split-feasibility-next/test_probe.py
```

Tests launch a fresh full matrix in their own optimization mode, verify expected outputs independently, and mutate source/reference in memory and reject a truncated ELF. Tests return 0; probes intentionally return 1. `receipt-v2-normal.json` and `receipt-v2-O.json` capture runs after snapshotting; disposable object/ELF paths in their commands no longer exist. `receipt-normal.json` predates the local snapshot change and is retained as history, not the current script's receipt. No exhaustive mutation, hostile ELF, caller-link, or concurrency guarantee is implied.
