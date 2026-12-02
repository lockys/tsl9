# D4E0 target-section symbol ambiguity (turn 18)

A self-contained copy of the turn 17 fresh compiler probe builds pinned original and split objects in both C and C++ modes. It reports every raw symbol in the target section, including binding/type and incoming relocation counts; section membership, not name absence, determines that inventory. The unmatched named target definition and the guarded expected original mapping symbol are reported separately.

Controls append real symbol-table entries to copies of each fresh ELF: aliases at offset 0 with target size, offset 0 with zero size, offset 2 with zero size, and a duplicate non-target mapping. Each control requires the exact change in the unclassified index set. Input and snapshot posthashes are checked before publishing observations. These are local observations, not alias proof or approval; all global and classification approval flags remain false. No target code is executed.

On the pinned Windows NDK environment:

```
python experiments/v4160-d4e0-symbol-ambiguity-turn18/test_probe.py
python -O experiments/v4160-d4e0-symbol-ambiguity-turn18/test_probe.py
```

The probe CLI intentionally exits nonzero because global approval remains false.
