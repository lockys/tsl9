# Nine-leaf data flags: bounded investigation, not authorization

`audit.py` pin-reads the local eight-leaf manifest, support script and aggregate script once, then parses those same bytes without executing them. It strictly checks the complete `data_flags` and `compile_one` function ASTs, compact window/opaque arms and data jobs expression. It expands the manifest's data profiles for 13 data units plus window and opaque, in both languages, and compares all tokens of 30 argv rows per receipt, including dependency and output paths. Guard differences include exact token indices and values. Both historical receipts are independently pinned. Duplicate JSON keys are rejected.

The jobs AST guard checks one data scheduling expression, not the complete lifecycle of `jobs` or all possible assignments and mutations. The comparison establishes uniqueness only for the 30 expected data keys; it does not establish uniqueness of nondata records. Tests mutate both pinned receipts in memory while retaining 306 rows and check specific missing/duplicate keys, token differences, and invalid output cases.

The two supplied receipts currently produce 30 matching rows each. This is **not a verified nine-leaf build**: the nine-leaf patch and its preservation of these expectations and scheduling are unresolved, as are other compile rows and link/objcopy records. The tool path is locally reconstructed from the historical probe's documented tool directory and this host's home; the `.exe` choice and historical home are assumptions, not binary identity or authorization. Receipt roots are post-observed lexical anchors, not independently authenticated; comparisons cannot establish their identity or filesystem containment. Pin hashes are local observations, not provenance. The historical trace covers the instrumented helper only, not every process invocation; it proves neither execution nor tool trust. The report always says `passed: false` and exits 1.

Run (no firmware, hardware, source script or historical command is executed):

```
python -B experiments/v4160-nine-leaf-data-flags-audit/audit.py
python -O -B experiments/v4160-nine-leaf-data-flags-audit/audit.py
python -B experiments/v4160-nine-leaf-data-flags-audit/test_audit.py
python -O -B experiments/v4160-nine-leaf-data-flags-audit/test_audit.py
```
