# 0x10402 actual caller: bounded offline link, fail closed

`probe.py` returns 1 and `passed: false` even when `checks_passed` is true. This is not formal integration, a full image link, or runtime evidence. No target execution, emulation, flashing, installation, or source-tree modification was performed.

## Actual caller and evidence

The actual source caller is `src/native/receive/record_field_transitions.c`, function `tsl9_record_field_transitions_block_10470`, input section `.text.tsl9_record_field_transitions_block_10470`. Its `R_RISCV_JAL` at section offset zero references `tsl9_state_leaf_entry_10402`. The compiled real caller object is linked at original PC `0x10470` against the real unsplit owner and against the derived owner plus the preceding experiment's unchanged pure-C candidate. Both C11 and C++17 give caller `eff03ff9`, decoded `jal ra, 0x10402`, equal to the reference. Moving the actual leaf section to `0x10404` changes the JAL and is detected. The probe checks the source anchor and compiled relocation independently.

The complete unsplit leaf at `0x10402` is `03d501058280`. Under the exact ordered manifest profile, the split candidate is instead `37450020035505058280` (10 bytes), in both languages. Trying to retain the next original owner section at its real `0x10408` fails with a linker overlap. To inspect the formal-profile caller and compare a retained section anyway, the bounded diagnostic moves `.text.tsl9_state_leaf_entry_10408` to `0x10480` in *both* unsplit and split links; its bytes `03c521058280` agree. This displaced section is not proof of original-layout integration. The diagnostic relaxed build retains it at `0x10408`, compares it against the unsplit link, and yields the full reference 6-byte split leaf. Other owner sections are garbage collected, not compared.

## Conditions and limitations

The ordered C and C++ arrays are read directly from pinned `src/source-build-manifest.json` profile `queue-consumer-a0-a5`, which names both original units. The diagnostic mode changes only the compiler `-mno-relax` flag; both link modes use LLD `--relax --relax-gp --gc-sections`. Removing `-mno-relax` is **not** the formal profile. The matching diagnostic leaf is conditional on assumed `__global_pointer$ = 0x20004000` and `tsl9_witness_10402 = 0x20004050`; they are diagnostic linker assignments, not evidence of actual live GP or witness ownership. Missing witness and duplicate original leaf links fail with their expected linker diagnostics. The missing-witness case places the retained section at `0x10480` in both modes and rejects a retained-section overlap diagnostic. Leaf reference matching requires both the original address and reference bytes. No fake caller or provider is introduced.

The small generated section-selection linker script is an experiment, not a real full-image linker layout. Addresses for the caller and retained owner are taken from original source ranges; `src/compact-layout.json` contains a candidate alias for `tsl9_events_external_10402`, but this direct caller already names the actual leaf and does not require that alias. The selected manifest and compact-layout are pinned and checked against the actual files. They do not supply a witness definition or sufficient complete selected-link layout. All other sections are GC'd and unresolved dependencies outside the retained closure are not tested. Formal witness provenance, layout, manifest/guard changes, complete owner equivalence, and full aggregate build remain unresolved. The original-layout overlap is a concrete blocker, not an invitation to treat the displaced diagnostic as a solution.

## Reproduce

Windows Python and the pinned existing NDK tools are required. The existing `receipt-normal.json` and `receipt-O.json` are historical, pre-review receipts; they do not reflect the revised checks. Receipts record tool paths, versions, SHA-256 pins, source/reference hashes, linker command lines and case results, but not compiler or readelf commands or output, nor test output. Inputs are pinned against the reviewed experiment snapshot and actual source; hashes are local drift checks, not provenance authentication. Temporary outputs are removed, and the recorded command paths are therefore historical.

```
python -B experiments/v4160-10402-caller-split-feasibility-next/probe.py
python -O -B experiments/v4160-10402-caller-split-feasibility-next/probe.py
python -B experiments/v4160-10402-caller-split-feasibility-next/test_probe.py
python -O -B experiments/v4160-10402-caller-split-feasibility-next/test_probe.py
```

Both tests pass; probes deliberately return 1. This trusts local filesystem, toolchain, Python and absence of concurrent mutation; rereads are not atomic. The ELF and relocation checks are bounded and not a general-purpose hostile-input validator.
