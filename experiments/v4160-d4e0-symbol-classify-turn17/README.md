# D4E0 symbol classification observation

`probe.py` builds pinned original and split units locally in C and C++ modes, without executing target code. `section_checks_passed` reports the section comparisons, their negative controls, and input/snapshot posthash checks. `passed` and `local_checks_passed` remain false. `classification_checks_passed` is false and classification scope is **unapproved**: there is no precise, independently derived expected classification baseline and mutation coverage is incomplete.

Raw inventories, deltas and classification rows are published only after input and snapshot posthash checks. They are observations, **not proof** of aliases, equivalence, linking, source-to-image correctness, target execution or hardware behavior. The regression tests check accounting, the observed unmatched D4E0 definition, and selected ambiguity/section mutations; they do not supply the independent expected proof required for classification approval. No validation-completed claim follows from them.

Run on the pinned Windows NDK environment from the repository root:

```
python experiments/v4160-d4e0-symbol-classify-turn17/test_probe.py
python -O experiments/v4160-d4e0-symbol-classify-turn17/test_probe.py
```

The probe CLI intentionally exits nonzero even when section checks pass, since global approval remains false.
