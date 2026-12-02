# D472 two-object relocatable link — incomplete, fail closed

`probe.py` builds the pinned split source and a renamed copy of the pinned pure C
candidate using the unchanged formal C and C++ flags, then invokes the pinned
LLD with `-r --no-relax`. Temporary files are created inside this directory and
removed afterwards. The candidate retains its `uint32_t` signature and an
unresolved hidden artificial `witness`; neither establishes the formal ABI or
a real RAM object. No target code is executed.

The current implementation does **not** complete the requested experiment. Each
language is attempted independently. Duplicate section names are rejected;
candidate-owned symbols, incoming edges and the two witness relocation targets
are checked before retained comparisons. Mapping-name normalization requires
validated, unreferenced mapping symbols. Diagnostics distinguish raw deltas
from deltas adjusted for the single expected witness; neither explains away
other changes. Candidate and linked sections are pinned independently to type
`SHT_PROGBITS` (1), flags 6, size 10, alignment 2, zero entry size/address/link/info,
and bytes `37050000035505008280`; each candidate relocation must fit four bytes.
For this pin, a separate Python `struct` ELF32 section-header decoder inspected
fresh formal-profile C and C++ candidate and linked objects during replay: all
four reported those same type, flags, size, alignment and bytes. The historical
`experiments/v4160-d472-codemodel-local/result.json` also records the bytes.
This spot check is not independent validation of the complete ELF or addrsig.

Remaining limitations: ELF identity and relocation-table links, addrsig
semantics, and actual event-caller alias binding are not independently
validated. The split input excludes even undefined references to the provider,
so it cannot prove a retained caller resolves to it. Synthetic mutation tests
are not a substitute for linked-object mutation controls. The partial inspector
must not be used to claim preservation or equivalence.

Run from the repository root:

```
python -B experiments/v4160-d472-split-reloc-link-local/test_probe.py
python -B -O experiments/v4160-d472-split-reloc-link-local/test_probe.py
python -B experiments/v4160-d472-split-reloc-link-local/probe.py
```

The current replay reports `INCOMPLETE_FAIL_CLOSED`: both language inspections
and their retained diagnostics fail with `ValueError: unsafe mapping symbol`.
The matrix unit tests exercise `check_models()` independently; the replay does
not call it. The previous stored replay reports `INCOMPLETE_FAIL_CLOSED` and unexplained
retained symbol differences in both languages. It predates the stricter checks;
it is not evidence that the current checks pass. Experimental flags, artificial
witnesses, or ABI-mismatched candidates are not proof of firmware, link, runtime,
or full-image equivalence.
