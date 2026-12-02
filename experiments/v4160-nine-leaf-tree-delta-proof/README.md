# Nine-leaf in-memory tree delta (fail closed)

Review: `nine-leaf-source-prep` proves only the source replacement, not a tree; its eight-source hash is a local observation. `eight-leaf-tree-declaration-proof` checks an eight-tree delta including modified manifest and build scripts, but expressly does not approve those guards. `nine-leaf-argv-policy` is partial: its 149-unit schedule includes manually interpreted window/opaque rules, not a full flags/link policy. None is build approval.

This model reads all 440 baseline files and validates their bytes against the previously pinned seven-leaf inventory (`6781d1…cc348`); no hash is approved by this experiment. It creates an in-memory copy only: replace the reviewed 10408 definition with its declaration, then apply the pinned source-prep 10402 transformation; add the exact reviewed 10408 leaf and exact source-prep 10402 leaf. It compares every original file and addition. All other files, including manifest and ordinary guard scripts, remain byte-identical. Consequently this is a deliberately minimal source-tree model, **not** a ready-to-build tree: the unchanged manifest and guards do not describe/accept the additions. No disabled attempt is executed.

The full reference BIN hash, leaf slices, caller bytes and decoded JAL rd/target are checked. The 149-unit finite mapping (132 + 13 + window + opaque + two leaves) is bounded by local historical manifests and pins, and every mapped source exists in the memory tree. The manifests are local historical records, not independently externally approved policy. Continuity catches a swap against the pinned eight manifest, but a consistent historical mapping swap may remain undetected; correctness of individual mappings is **unresolved**, not approved. Window/opaque scheduling is manual interpretation, not a mechanically proven build schedule. No argv is executed. Pins are local receipts, not external authorization. This proves neither generator behavior, build, flags, witness/gp address, link, image, nor hardware behavior.

The prep file is read once, pinned, and parsed as AST; only unique literal constants are extracted, never executed. Transform and validation are implemented locally. The 10408 leaf bytes are local embedded bytes pinned by their hash; the 10402 leaf bytes are the literal in the pinned prep snapshot. Separately, each local `v4160-10408-pure-c/leaf.c` and `v4160-10402-pure-c/leaf.c` is pinned and checked for the corresponding unsigned volatile witness declaration and return fragment, as are the respective generated leaf bytes. These fragment relationships are not proof of complete equivalence or external approval.

Filesystem reads are non-atomic; Python and absence of concurrent replacement are assumptions. Symlinks/reparse and special files inside the scanned baseline are rejected; file metadata, ACLs, hard links, streams and empty directories are not proven. The expected inventory only fixes file paths and contents. Tests mutate real bytes in memory after loading pins, so mutations reach their relevant checks without silently repinning them; exact reasons are checked. Duplicate and reference tests are finite, not exhaustive.

Replay (both audits intentionally exit 1 and report `passed:false`):

```
python -B experiments/v4160-nine-leaf-tree-delta-proof/audit.py
python -O -B experiments/v4160-nine-leaf-tree-delta-proof/audit.py
python -B experiments/v4160-nine-leaf-tree-delta-proof/test_audit.py
python -O -B experiments/v4160-nine-leaf-tree-delta-proof/test_audit.py
```

If any pinned snapshot is unavailable or mismatched the audit fails closed; it never writes a tree. Reacquire the previously pinned inventory and corresponding baseline, then replay these commands; do not substitute a freshly computed hash. `tree_delta_checks_passed` is only the bounded model result, not overall success.
