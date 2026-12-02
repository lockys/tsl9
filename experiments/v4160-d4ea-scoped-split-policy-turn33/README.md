# D4EA scoped split policy: proposal only

This is a closed-world, offline declarative proposal, not an approval, a changed guard, or a proof. `policy.py` enumerates the unsplit origin and curated unit, historical identity, d4ea section and symbol, and diagnostic witness whose provenance remains unresolved. The baseline is the ordinary per-unit C/C++ source and object comparison; it must not be weakened for unaffected units. Simply removing the target from the curated unit does not pass that baseline. A scoped change would first require independently proven fresh tool/input provenance, complete allocated bytes and sections, full relocation comparison and resolution, and a complete caller inventory and resolution. These are necessary conditions, not sufficient approval; no mechanism here can authorize a change.

`bounded` means only that the supplied declaration matches the fixed literal facts, with exact nested keys, types and list order. It does not read or authenticate files or verify the stated facts. The fixed hashes and reference bytes are historical claims from `experiments/v4160-d4ea-source-contract-turn30/README.md`, not fresh evidence. Caller-provided evidence, including fabricated success receipts, is never evaluated and has no effect on policy. Every result has `allowed: false`, `passed: false`, `inferred_equivalence: false`, and `policy_effect: none`. No equivalence, caller completeness, tool provenance, runtime behavior, or split safety is inferred. The diagnostic witness cannot establish source provenance or replace the original per-unit baseline.

Use the indexed Python interpreter, from the repository root:

```
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -B experiments/v4160-d4ea-scoped-split-policy-turn33/policy.py
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -OB experiments/v4160-d4ea-scoped-split-policy-turn33/policy.py
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -B -m unittest discover -s experiments/v4160-d4ea-scoped-split-policy-turn33
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -OB -m unittest discover -s experiments/v4160-d4ea-scoped-split-policy-turn33
```

The report intentionally exits 1 in both modes. Tests exercise the real evaluator over all 81 combinations of absent, failed and claimed-passing fabricated evidence components, plus declaration mutations. No existing scripts are imported or executed; no compiler, target, hardware, or external analysis tool is used.
