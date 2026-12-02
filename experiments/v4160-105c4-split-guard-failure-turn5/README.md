# 105c4 split: per-unit guard failure model

`check.py` reads the pinned `scripts/verify-curated-source.py` as bytes and parses its AST, never imports or executes it. The exact `audit` guard is `need(pair[0] == pair[1], 'Function code/allocation/relocations differ after source organization: ' + unit['name'] + '/' + mode)`; `need` raises `ValueError` on false. AST anchors also identify unit selection, `facts` collection and the nonempty allocated-section fields. The complete formal comparison includes functions, allocated sections and byte counts, relocations, UND and global ABS; this miniature deliberately reproduces **only** allocated-section equality, using raw bytes rather than SHA-256 for section content. It does not execute the actual guard, prove complete object equality, or approve a split.

The independent bounded ELF32 parser reads actual locally pinned historical objects under `build/curated-source/feature-state-records-20261025-v1/feature-state-records/{c,cpp}/{origin,curated}/unit.o`. The locally measured whole-object hashes are fixed in the script, not external trust roots. In each mode both baseline inventories contain 112 matching nonempty allocated sections; target `.text.tsl9_feature_state_records_provider_105c4` is `034535007115133515008280`. A deep copy of the curated inventory loses only that section and the miniature raises exactly the formal guard's mode-specific message. A separate in-memory byte mutation of a fresh copy also fails with the same message; neither is a compiled fresh split object.

The earlier `experiments/v4160-105c4-fresh-split-compare-turn/README.md` reports that an actual fresh split lacked only the target allocated section in both modes. This experiment does not replay or authenticate that observation: its receipt is local context, not a root of trust. Conditional on that observation and the pinned source guard remaining applicable, the missing list entry alone makes `pair[0] != pair[1]`, regardless of additional fact differences. This is a data-model consequence, not an observed execution of the original guard. Nonempty section order is retained; SHT_NOBITS has no raw content. The bounded parser is not a full ELF validator. Hash checks and pre/post reads are local regression checks and cannot eliminate races.

Run from the repository root:

```sh
python -B -m unittest discover -s experiments/v4160-105c4-split-guard-failure-turn5 -v
python -B -O -m unittest discover -s experiments/v4160-105c4-split-guard-failure-turn5 -v
python -B experiments/v4160-105c4-split-guard-failure-turn5/check.py
python -B -O experiments/v4160-105c4-split-guard-failure-turn5/check.py
```

The diagnostic always reports global `passed: false` and exits 1, including under `-O`; `model_checks_passed` is only the bounded local model result. No formal guard is changed, no compiler or target is run, and no hardware is accessed.
