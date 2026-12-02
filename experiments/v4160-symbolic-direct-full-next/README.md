# Direct full graph with symbolic TX — incomplete

This is an **unfinished, fail-closed experiment**, not a full-graph result. It starts from `v4160-105c4-closure-next/dispatcher_closure_link.py` and attempts to inject the symbolic TX and compiled conditional RAM objects into its real 85-fragment link. Nothing here establishes firmware, runtime correctness, ABI, or flashability.

Run offline, using an existing closure baseline:

```text
python -B experiments/v4160-symbolic-direct-full-next/verify.py --baseline <aggregate-baseline-directory>
python -O -B experiments/v4160-symbolic-direct-full-next/verify.py --baseline <aggregate-baseline-directory>
```

Both runs were attempted with the local `tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db`. Both terminate with `INCOMPLETE_FAIL_CLOSED` and exit 1. The existing full-graph aggregate has no 280-byte `.text.tsl9_tx_composite` owner: the TX address range `0x8a56..0x8b6e` consists of 13 separately selected sections, beginning with `.text.tsl9_filter_external_8a56` (8 bytes) and ending with `.text.tsl9_transport_bare_return_8b6c` (2 bytes). By contrast, the selected-RAM experiment replaces one composite owner from a different aggregate. Its owner-removal and eight-reference projection cannot be applied unchanged here.

The attempted integration checks for this incompatible ownership before changing the link. The proposed injection and RAM checks after that guard have **not been reached or validated**. In particular, no direct combined full graph, 76800-byte comparison, TX/RAM provider ownership, strict negative controls, or no-PT_LOAD result is claimed for this experiment. The normal and optimized runs do not establish either C or C++ success.

## Saved-aggregate substitution probe

`strip_tx_probe.py` is a narrower, separate ET_REL integration experiment; it does not alter `verify.py` or any existing graph scripts. Run it offline with the saved baseline and existing NDK tool directory:

```text
python -B experiments/v4160-symbolic-direct-full-next/strip_tx_probe.py --baseline <aggregate-baseline-directory> --tool-dir <ndk-llvm-bin-directory>
python -OB experiments/v4160-symbolic-direct-full-next/strip_tx_probe.py --baseline <aggregate-baseline-directory> --tool-dir <ndk-llvm-bin-directory>
```

Both runs completed their checks for all four pinned saved C/C++ candidate-aliases and unplaced aggregates. The reopened object is checked against the surveyed SHA-256 before use. The probe reads each RELA `r_info` symbol ordinal directly, makes only the 13 section-owned globals undefined in a private copy, and strips the 13 TX sections. It checks retained allocated contents and non-TX relocations, then compiles `v4160-tx-split-symbol-compat-next/tx.c` and the conditional RAM source and performs an `ld.lld -r` co-link. It checks the eight inbound records, 13 projected aliases and the TX HI20/LO12 relocation pair, including exact section-backed RAM resolution. The nine internal split relocations are removed with their sections.

Across the co-link, retained allocated sections must have identical metadata and bytes (NOBITS has no bytes), their section-backed symbols must match as multisets, and retained non-TX relocations must match semantically. Only new TX and RAM allocated sections are permitted; retained section merges or content changes are rejected, while section-index renumbering and resolution of the projected TX symbols are permitted. Undefined, absolute, and non-allocated-section symbols are not comprehensively compared. Mutation controls exercise wrong inbound ordinal and addend, a removed retained relocation, a wrong TX RAM reference, and missing TX/RAM providers against these checks; duplicate TX/RAM providers must be rejected by `ld.lld -r`. These are targeted controls, not exhaustive mutations. Temporary objects are deleted; no BIN or baseline is modified.

Both successful probe runs still emit `SAVED_AGGREGATE_ET_REL_PROBE_ONLY`, `passed: false`, and exit **1**, because the overall integration remains incomplete. A check or tool failure emits `INCOMPLETE_FAIL_CLOSED` and also exits 1; distinguish the statuses rather than treating exit 1 as probe completion.

This result does **not** incorporate the 85 fragment objects, establish the fragment alias, place the graph, or check full-image bytes, PT_LOAD, overlap, or runtime behavior. The preserved-relocation comparison uses the actual symbol-table ordinal to identify the original target, then compares semantic fields across renumbering; it is not a proof about fixed-offset branches or indirect references. The saved objects are pinned but are not freshly generated graph inputs.

## Saved aggregate TX inventory

`survey_tx.py --baseline <aggregate-baseline-directory>` reads four full-SHA-256-pinned saved ET_REL aggregates (unplaced and candidate-aliases, C and C++), checks the pinned parser and layout, and emits all 13 TX sections, their input hashes, every section-owned symbol, and incoming, internal and outgoing RELA records. It returns exit 1 with `TX_INVENTORY_ONLY_FAIL_CLOSED`: this is an inventory, not a successful link. Pins identify these local saved artifacts; they do not establish provenance or identify freshly generated stock/candidate aggregates.

All four saved objects have an exact 280-byte contiguous partition, 39 section-owned symbol entries (13 global functions, 13 local mapping symbols, 13 local section symbols), eight incoming relocations from outside the partition to `tsl9_filter_external_8a56`, nine internal relocations and no outgoing relocations from the partition. These are relocation records, not an exhaustive control-flow analysis: fixed-offset branches and indirect references are not covered. The 13 global function names are potential externally visible bindings even though only the entry has incoming relocations in these aggregates. The symbolic TX source currently exports the entry, but not all 12 other original global names; simply deleting the sections would therefore change symbol ownership/interface. The emitted records retain exact owners, offsets, types, addends and symbol attributes for the next integration step.

Offline regression tests (also run with `-O`) use `TSL9_BASELINE` pointing to the saved baseline and execute `python -B experiments/v4160-symbolic-direct-full-next/test_survey_tx.py`. They exercise the pinned inventories and reject an incorrect full hash and missing/overlapping TX plan rows. These are inventory-level negatives, **not** missing/duplicate/wrong-provider linker or byte-mutation controls.

To continue, verify the exact freshly generated stock and candidate aggregates and real fragment references, preserve all required external symbol names and ownership while replacing the 13 sections without overlaps, preserve the original graph's provider/fragment checks, then exercise real strict missing, duplicate, wrong-provider and byte-mutation negatives on both languages. Prove default-byte provenance and verify every linked input is the actual fragment ET_REL. All generated artifacts must remain temporary; do not modify the baseline, BIN, formal source, or index.
