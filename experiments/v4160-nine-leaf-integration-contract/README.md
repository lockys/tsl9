# Nine-leaf integration preconditions — incomplete, not approved

This read-only diagnostic compares the relevant seven-baseline source, seven existing split-leaf paths, manifest and three guards with formal files. It verifies each baseline file against the previously pinned 440-file inventory; it does **not** verify the entire tree. The source-prep script is pinned and parsed as literal AST, never executed. An in-memory baseline source candidate uses two unique exact replacements and adjacency checks; it is not applied to formal files. The baseline manifest's exact SHA guard, count guards, duplicate JSON keys and duplicate manifest entries are checked. Negative tests exercise missing/duplicate old text, adjacency, changed or duplicate hash guard, count guard and strict JSON. No generator, firmware, old run, compiler or linker is executed.

## Required local inputs and trust boundary

The entry point sets `ROOT = Path(__file__).resolve().parents[2]`: that canonical root and resolution of the caller/entry path are a **trusted boundary**. Checks lstat each accessed path and its ancestors for symlinks and Windows reparse points, including dangling links, but do not validate the pre-resolution entry path. Parent directories on Windows may themselves be symlinks or reparse points; such paths are rejected after resolution where visible. These checks are non-atomic and cannot prevent concurrent replacement.

The required pinned inventory is `experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json` (440 entries); the required pinned prep is `experiments/v4160-nine-leaf-source-prep/probe.py`. Under `experiments/v4160-seven-leaf-aggregate/run-normal/tree/`, the required inventory-pinned files are:

- `src/native/receive/state_leaf_reads.c`
- `src/native/receive/state_leaf_{a968_pic,b3e4_pic,b3ee_pic,b3f8_pic,d190_gp,d754_gp,f992_gp}.c`
- `src/source-build-manifest.json`
- `scripts/source-build-support.py`, `scripts/verify-curated-source.py`, `scripts/verify-source-aggregate.py`

These local artifacts may be untracked or missing; the diagnostic does not determine Git status. Tests require the inventory, prep and their used baseline files with the pinned bytes; a missing or modified input fails setup.

Observed in the previously inspected local tree (not a Git-status claim): formal `state_leaf_reads.c`, manifest, support and aggregate script differ from the seven baseline; the seven split-leaf source paths are absent. `verify-curated-source.py` matches. Both new leaf paths are absent. The baseline manifest has 180 file entries, 132 native and 13 data units. These observations make the seven-baseline transformation inapplicable directly to the current formal tree. The stated required delta is a *baseline model*, not a proven minimal formal patch: reconciliation and independent approval are needed first.

The reviewed tree-delta proof and 10402 ET_REL/link experiments are prior bounded evidence, not re-executed here. This diagnostic does **not** prove all nine witness identities, symbol ABIs, caller relocations, live gp, source provenance, generator policy, or exact complete manifest/guard updates. In particular an isolated linked leaf or a local hash is not evidence of live gp or approval. These remain explicit blockers; no local pin self-approves. Filesystem reads are non-atomic; metadata, hard links and concurrent changes are not proven. Only path/content observations are made.

```
python -B experiments/v4160-nine-leaf-integration-contract/audit.py
python -O -B experiments/v4160-nine-leaf-integration-contract/audit.py
python -B experiments/v4160-nine-leaf-integration-contract/test_audit.py
python -O -B experiments/v4160-nine-leaf-integration-contract/test_audit.py
```

Both audits deliberately report `passed: false` and exit 1. Tests exit 0 when their finite checks succeed.
