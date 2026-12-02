# Incremental baseline adapter (offline, fail closed)

`baseline_adapter.py` wraps the existing observer callback rather than editing it. It copies the **actual** baseline and candidate stripped and combined objects for both modes while the parent's temporary directory exists. `capture()` retains the paths in its own context-managed temporary directory until context exit. The wrapper temporarily replaces a module function and is not thread-safe or reentrant.

It checks the input and combined SHA against the observer, records a SHA of the actual stripped object, parses ET_REL inventories, verifies the 13 old TX sections are absent, `.text.tx` is 280 bytes, all 13 projected definitions, the RAM relocations/provider, and all eight incoming relocations before and after replacement. It repeats source-to-stripped allocated section attributes and bytes, retained symbols and non-TX relocation fingerprints, as well as the parent's stripped-to-combined preservation checks. SHA agreement is an identity check against the same observer, not an independent provenance or reference-image proof. `validate()` requires a trusted expected digest for identity: supplying a digest freshly computed from an untrusted object does not establish TX byte identity or semantic correctness.

The captured paths are mutable. Consumers must call `verify_captured(item, parent)` immediately before using either path; it rechecks both stored digests and the combined structural checks. This is not atomic with a later linker open: prevent concurrent writers or materialize verified bytes in a controlled location to avoid a time-of-check/time-of-use race. Each mode's baseline item exposes `diagnostic_only` and `parent_assessment`; these paths remain diagnostic-only even when parent comparisons match. Parent mismatches do not block diagnostic capture. Missing or non-boolean comparisons are classified as incomplete, distinct from a completed mismatch. The CLI includes separate baseline and candidate inventories, `passed` and `flashable` remain false, and exit is always 1. This adapter does not perform an 85-object dispatcher co-link.

## Reproduce

Set `TX_BRIDGE_BASELINE` and `TX_BRIDGE_TOOLS` if different from the local paths below. From the repository root:

```text
python -B -m unittest discover -s experiments/v4160-fresh-tx-dispatch-bridge-next -p test_baseline_adapter.py
python -O -B -m unittest discover -s experiments/v4160-fresh-tx-dispatch-bridge-next -p test_baseline_adapter.py
python -B experiments/v4160-fresh-tx-dispatch-bridge-next/baseline_adapter.py --baseline <baseline-dir> --tool-dir <llvm-bin-dir>
python -O -B experiments/v4160-fresh-tx-dispatch-bridge-next/baseline_adapter.py --baseline <baseline-dir> --tool-dir <llvm-bin-dir>
```

Local baseline: `C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db`. Tools: `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin`. The parent also uses its separately configured pinned tools and saved inputs; this is fresh relinking, not fresh compilation of all inputs. The baseline is temporary and may not exist on another machine.

Normal and optimized tests cover both C and C++ captures, parent failures and fail-closed CLI output. They relink the captured object with `ld.lld -r` after parent cleanup, check cleanup on context exit, and reject retained-byte and non-TX relocation mutations in the stripped object, plus TX byte with original SHA, incoming relocation addend and TX section size with recomputed SHA. They also demonstrate that a changed TX byte with a recomputed digest passes the selected structural checks. The parent observer additionally runs its own mutation/missing/duplicate controls. This single-object partial relink is a lifetime test, **not** dispatcher placement or final-link evidence. Both CLI invocations exited 1 as designed; `capture-result.json` and `capture-result-optimized.json` are identical.

C combined: SHA-256 `5a1e65b390e862d581a8e1d531298c97bb9da7a6f72805dda65e3b0fcc3ce981`, 1,642,752 bytes, 10,944 sections, 6,314 allocated, 5,289 relocations. C++ combined: SHA-256 `a95753f3aba7c4756c3ecba3c3d4a12e6226fef1cba91bc8f7352718206ac280`, 1,643,800 bytes, 10,946 sections, 6,315 allocated, 5,312 relocations. Both have eight retained incoming TX relocations. Full inventories and stripped hashes are in the result files. Six parent comparison failures remain: C and C++ each fail `symbol_projections_equal`, `alias_symbol_projections_equal`, and `owner_equals_split_plus_leaf`.

Not demonstrated: 85-fragment placement, final ELF/BIN or PT_LOAD checks, final RAM address/ownership, independent TX byte identity, runtime behavior, firmware suitability, or device execution. The original README describes the remaining dispatcher and negative-control work; this note supersedes its preflight-only status, not those limitations.
