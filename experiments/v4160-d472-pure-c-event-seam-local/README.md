# D472 pure-C event seam (offline ET_REL)

This experiment compiles the pinned original event source with its manifest C ring-bank profile, the pinned leaf source with the D472 definition removed, and the pinned pure-C candidate renamed to the D472 provider, both with the manifest C queue-consumer profile. It performs an offline `ld.lld -r --no-relax` link, then a second relocatable link applying the layout's symbolic alias. Inputs, tools, profiles and dependency closure are checked; generated files live in a temporary directory here and are removed. Existing experiments are imported only after digest checks and are not modified.

Run from the repository root:

```
python -B experiments/v4160-d472-pure-c-event-seam-local/test_probe.py
python -B -O experiments/v4160-d472-pure-c-event-seam-local/test_probe.py
python -B experiments/v4160-d472-pure-c-event-seam-local/probe.py
python -B -O experiments/v4160-d472-pure-c-event-seam-local/probe.py
```

`result.json` and `result-opt.json` are preserved historical offline observations; they predate the expanded provenance schema. Fresh stdout reports include the caller, referenced symbol and provider identities, effective target, observed and expected hashes, generated artifact and dependency hashes, command arguments, working directory, tool version output, Python version and optimization mode. Temporary artifacts are deleted, so the report alone cannot independently reparse them. Tool processes receive only SystemRoot/WINDIR when present and temporary-directory variables; their actual values are recorded. Hashes and dependency checks do not pin loaded DLLs, the OS, Python runtime, or all host behavior, and do not prevent concurrent modification between checks and use. No hermetic build is claimed.

The historical receipts are actual offline observations. They record a type 17 JAL at offset 4, bytes `ef000000`, but do not contain enough symbol details to independently verify the effective section/value target. Fresh reports include those details. The candidate section has pinned bytes `37050000035505008280` and two relocations to the artificial hidden undefined `witness`. There are 34 named undefined symbols, listed in each receipt. The wrong alias is a separate real link; absent candidate, deleted/type-mutated JAL, and changed witness relocation are in-memory mutations of the inspected object. Each must fail for its specific expected reason.

Mapping symbols are a **separate raw diagnostic inventory**, including section indices, ABS owners and relocation references, not a normalization or equivalence predicate. The observed event/split/candidate/unaliased/aliased inventories have 193/46/3/242/242 rows, including 0/0/0/3/3 ABS rows respectively. No blanket conclusion about ABS symbols follows. Retained-object projection remains **unproven and fail-closed**; this experiment does not invoke or weaken the existing retained projection predicate.

The caller check rejects additional relocation starts within the four JAL bytes, but does not rule out a relocation beginning earlier whose span overlaps them. The result establishes only this inspected symbolic seam in ET_REL under the tested C profiles and controls. It does **not** establish ABI compatibility (including the changed signature), final relocation range or binding, real witness/RAM binding, runtime behavior, retained-object equivalence, or full BIN/firmware equivalence. No target execution, emulation, flashing, or installation is performed.
