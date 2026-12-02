# Leaf `-fno-ident` offline differential

This is a leaf-only observation, not an approval or aggregate solution. Fresh copies of the pinned real leaf source are compiled with the complete `queue-consumer-a0-a5` C and C++ manifest profiles, `-Dleaf=tsl9_feature_state_records_provider_105c4 -nostdinc`, with and without `-fno-ident`. Each input is independently linked with `ld.lld -m elf32lriscv -r --no-relax`. No target code is executed. All build files are in a unique system temporary directory, deleted on completion; original source, manifest and tools are checked by SHA-256 before and after. Tool versions, profiles, target bytes, mapping rows, parsed relocation inventories, selected metadata bytes, and addrsig identities where resolvable are recorded in the JSON receipts. This is not a complete object inventory: other sections and symbols, ELF header flags, and their contents are not compared.

## Results: both profiles, normal and optimized Python

* Control has a `.comment` section and `$d` mapping in both input and linked output; `-fno-ident` has neither. Remaining normalized mapping rows agree, including the `.leaf` `$x` and the input `.riscv.attributes` `$d`. The latter is `SHN_ABS` (`SPECIAL:fff1`) after linking in both variants. Attribute section bytes are unchanged.
* The 12 target bytes are `034535007115133515008280`; target symbol attributes match (global function, size 12, offset 0, section `.leaf`). Both complete relocation inventories are empty in all stages.
* Input addrsig links point to their respective symbol tables; both decode to the same single target identity. **Raw bytes differ**: control `05`, no-ident `04`, reflecting different symbol indexes. Thus `all_recorded_checks_and_controls` is false: it deliberately includes raw equality, not merely identity equality. These are input observations, not proof about aggregate raw streams.
* Linked outputs have addrsig `sh_link=0`; raw bytes are recorded but entries are never decoded or resolved. `linked_addrsig_identity` and `linked_addrsig_identity_resolved` are false. Complete success requires both resolution and matching complete decoded identity lists including the target, as well as all other recorded checks and controls.
* Synthetic negative controls exercise the comparisons, including a resolved-but-different linked inventory. Tests also send bounded, mutated copies of a freshly compiled real leaf object through this experiment's `inspect`: duplicate addrsig sections, invalid and non-symbol-table links, truncated ULEB, and out-of-range indexes. Fresh results assert each check individually. Eight tests pass under each Python mode. Both experiment receipts complete.

## Reproduction

From the repository root, using the specified Python executable (PowerShell):

```powershell
$p = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$d = 'experiments/v4160-leaf-no-ident-next'
& $p -B "$d/experiment.py"
& $p -B -O "$d/experiment.py"
& $p -B "$d/experiment.py" --gate
& $p -B "$d/test_experiment.py"
& $p -B -O "$d/test_experiment.py"
```

Default observation mode exits zero when execution succeeds even if `complete_success` is false; callers must parse the JSON. `--gate` instead exits nonzero unless `complete_success` is true, and currently exits 1. Either mode exits nonzero on execution failure. The stored receipts are `observation.json` and `observation-opt.json`.

## Limitations

This does not rebuild a 140/141-input aggregate or replay aliases, and does not establish disappearance of the aggregate discrepancy. ABS mapping, strict aggregate raw addrsig inequality and invalid aggregate `sh_link` remain unresolved. No changes are made to the strict gate, sources, compiler profile or official build; adopting the flag needs separate review. Neither ABI, placement, firmware equivalence nor device behavior is established. Comparisons normalize mapping-number suffixes while preserving section, kind, value, size, info, other and multiplicity. Real-object malformed controls exercise this inspection path but do not establish aggregate or alias behavior. Tool subprocesses run on the host with a restricted environment and temporary working directory, not a sandbox; tool hashes do not authenticate the toolchain or pin OS dependencies, and file checks do not prevent concurrent replacement. No device operations were used. Imports do not change the interpreter's bytecode setting; use `-B` as shown to avoid repository bytecode files.
