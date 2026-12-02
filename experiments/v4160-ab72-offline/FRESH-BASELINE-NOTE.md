# Fresh stock baseline and AB72 diagnostic replay

A new baseline was built from the current pinned source using the unchanged
`scripts/verify-source-aggregate.py --compact-map` gate. The gate reported
140 fresh objects, 72 aliases and seven remaining undefined symbols in each of
C and C++. Its four unplaced aggregate outputs had the same SHA-256 values as
the saved baseline recorded in
`experiments/v4160-105c4-real-object-contract-next/AGGREGATE-BASELINE.md`.
The fresh output directory was:
`C:\Users\locky\AppData\Local\Temp\tsl9-ab72-fresh-baseline-5325ed1bf5ea4d4b948fe7ff503440cd`.

Without changing the stock source or gate, `owner_split_diagnostic.BASELINE`
was pointed to that fresh directory and `full_graph_probe.experiment()` was
run in normal and Python `-O` modes. In both runs, both language profiles
reported `isolated_checks_passed=true`, `passed=false`; their candidate graphs
each covered 76,800 selected bytes with zero differences against the pinned BIN.
Those graphs include the direct dispatcher fragments, original caller and the
AB72 split candidate. See `FULL-GRAPH-NOTE.md` for precisely what is compared,
what is discarded and the assumed numeric witnesses.

`fresh_graph_probe.py` now repeats this sequence in a new temporary directory:
it pins the stock verifier, source support, the three LLVM executables and four
expected aggregate hashes; verifies the stock gate receipt; invokes the
existing diagnostic graph using the newly built objects; and checks the inputs
again afterward. `test_fresh_graph_probe.py` runs the sequence and negative
controls in normal and `-O` modes. Pins do not cover every transitive script,
header, library, executable dependency, build-time race, or tool provenance.
The diagnostic result deliberately remains `passed=false`.

This is a fresh stock build followed by the existing isolated substitution,
not integration into the stock source gate. The command used the current local
compiler and its dependencies; matching outputs do not authenticate their
provenance, prove independent implementations, resolve provider ABIs or prove
hardware behavior. The diagnostic graph has no PT_LOAD and is not flashable.
