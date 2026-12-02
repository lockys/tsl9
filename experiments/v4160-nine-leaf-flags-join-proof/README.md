# Nine-leaf flags join (offline, incomplete)

`python -B audit.py` reads the two SHA-pinned receipts and the reviewed, SHA-pinned helpers. It executes only the verified helper buffers; the leaf helper independently pins and executes its verified ordinary/policy helper buffers. Analyzed historical scripts are parsed as AST/data, not executed. Receipt roots are lexical anchors, not provenance. The result is always `passed: false` / exit 1, not an authorization or a signature.

In each receipt the reviewed ordinary audit covers 246 identities, data 30, and proposed leaf 18. The four omitted identities are `irq-flag-leaf` and `state-leaf-reads`, in both modes: the ordinary helper excludes names containing `leaf` even though neither is among the proposed special leaf identities. Their pinned manifest profile comparisons are recovered as provisional ordinary rows: 250 + 30 + 18 = 298. There are no category-inventory overlaps in the observed data. This recovery is not a proof of the full jobs/patch AST.

The join reports per-mode/unit flag comparisons, duplicate, missing, overlap, category and source correspondence errors, and a root-normalized cross-run comparison only when coverage is unambiguous. It cannot establish the ninth full patch, scheduling, compiler bytes, trace completeness, source provenance or link/objcopy semantics. A matching row does not make those claims true.

Tests use in-memory mutations of both pinned receipts; no target compilation, execution, hardware, or historical run modification:

```
python -B test_audit.py
python -B -O test_audit.py
```
