# 0x105c4 split-layout next — incomplete, fail closed

This is offline diagnostic evidence, not formal integration, an ABI proof, a complete original layout, or a firmware image. No target was run. Existing formal files and guards were not changed. The tree was already dirty; no cleanup of pre-existing files was attempted. The BIN mapping `PC = 0x8000 + offset` is an assumption, not independently proved here.

## Avoiding duplicate work; current replay

The requested six-section, non-relaxed original-address selected link was already published in `experiments/v4160-105c4-six-section-published-split/`. Rather than present it as new, this investigation replayed that unchanged probe in normal and optimized Python. `replay.json` and `replay-O.json` are the fresh stdout: each returned exit 1, `passed=false`, `selected_checks_passed=true`. C11 and C++17 original and split links each matched 94 selected bytes across six sections. Both caller instruction pairs match the BIN: 0x1094c `17050000130585c7`, 0x10be4 `970600009386069e`. The leaf `[0x105c4,0x105d0)` is `034535007115133515008280`. Relocation checks cover seven explicitly listed input tuples, not all relocations. The links deliberately discard other sections, including addrsig, and contain no PT_LOAD; they do not establish complete layout or fallthrough. They do not compare bytes starting at 0x105d0.

The retained six-section replay records hashes and results but not its actual compile argument vectors; those vectors are reconstructible from the pinned source and manifest, not independently attested by the saved stdout. The addrsig probe uses different additional flags and is not evidence of those vectors.

The prior probe's tests were replayed in `tests.txt` and `tests-O.txt`: six passed in each mode, including input pin, missing tool, ELF/symbol mutation, relocation tuple, missing-leaf, wrong-address and wrong-leaf checks. See that experiment's README for exact test coverage and limitations; these are not new tests invented here.

## New boundary attempt and negative test

`boundary_probe.py` is a copy of that existing probe with exactly one selected input section added: `.text.tsl9_feature_state_records_provider_105d0` at 0x105d0, six bytes, and the corresponding expected `R_RISCV_RVC_BRANCH` tuple `(section, 4, 44, tsl9_feature_state_records_block_105e8, 0)`. Existing checks remain intact. It first compiles the pinned split and original objects and attempts the original link, but LLD rejects the branch to `tsl9_feature_state_records_block_105e8` because the referenced section is discarded. The exact diagnostics are in `boundary.json` and `boundary-O.json`. Before that C original-link failure, the selected input relocation tuples were checked for both C owner and split objects, including the boundary tuple. The C split link and all C++ boundary links were not attempted. No extended link or boundary-byte comparison was completed, and the input tuple check does not prove the final branch destination. The branch target must be included and its own dependencies resolved under explicit original placement rather than treating a discarded target as valid. The reconstruction's `0x105e8` block has a jump relocation to `0x105e4`; separately, the untaken path from `0x105d0` falls through `0x105d6` and then potentially `0x105dc`. This source-level observation is not independent verification of the original instruction stream. This one-step extension is not a proof of the minimum closure.

`test_boundary.py` is a new negative regression: it requires that exact discarded-successor diagnostic, exit 1 and both failure booleans in a real subprocess. `boundary-tests.txt` and `boundary-tests-O.txt` record a pass in each mode. A pass means the blocker was correctly detected, not that the integration passed.

## Addrsig and remaining blockers

The unchanged `experiments/v4160-105c4-addrsig-remap-next/probe.py` was replayed in both modes; `addrsig.json` and `addrsig-O.json` retain its full output, including exact ordered C and C++ formal flags under `profiles`, input and tool hashes, LLD command vectors, symbol mapping and failed ICF diagnostics. Both exit 1 with `passed=false`, `checks_passed=false`, `observation_complete=true`. In that specific partial link `.llvm_addrsig` has `sh_link=0`: raw numeric entries cannot establish remapped symbol identities. The separate selected final link discards it. No preservation claim follows. See the prior README for the safe-ICF warning and all-ICF branch range failure.

The formal verifier `scripts/verify-curated-source.py` compares origin and curated facts per translation unit. The split removes the target allocation from the original owner, so the modeled guard `Function code/allocation/relocations differ after source organization: feature-state-records/<mode>` is a genuine formal integration blocker, not permission to weaken that check. The actual formal guard was not executed against a modified formal unit here. Source provenance, unit inventory and manifest changes would require separate review. Indirect callers, ABI/register preservation, adjacent layout, complete relocation closure and full BIN remain unproved.

## Reproduction and pins

Set `TSL9_NDK_BIN` to the existing NDK directory `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin`. Run from the repository root with Python 3.9+:

```text
python -B experiments/v4160-105c4-six-section-published-split/probe.py
python -OB experiments/v4160-105c4-six-section-published-split/probe.py
python -B -m unittest discover -s experiments/v4160-105c4-six-section-published-split -v
python -OB -m unittest discover -s experiments/v4160-105c4-six-section-published-split -v
python -B experiments/v4160-105c4-split-layout-next/boundary_probe.py
python -OB experiments/v4160-105c4-split-layout-next/boundary_probe.py
python -B experiments/v4160-105c4-split-layout-next/test_boundary.py
python -OB experiments/v4160-105c4-split-layout-next/test_boundary.py
python -B experiments/v4160-105c4-addrsig-remap-next/probe.py
python -OB experiments/v4160-105c4-addrsig-remap-next/probe.py
```

Input and tool identities are pinned and reported in `replay.json` and `addrsig.json`; the manifest hash is `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`. The exact ordered profile arrays are recorded in `addrsig.json`, not reconstructed from an unordered flag set. The selected link adds `--no-default-config`, `-nostdinc`, a controlled `stdint.h` include for owner/callback, and candidate rename `-Dleaf=tsl9_feature_state_records_provider_105c4`; LLD uses `--no-undefined --no-relax --gc-sections --fatal-warnings`. The probes hash-check their inputs and tools; hashes identify local bytes, not trusted provenance. Python, OS and tool dependencies are not comprehensively pinned. No network, install, emulation or flashing was used.
