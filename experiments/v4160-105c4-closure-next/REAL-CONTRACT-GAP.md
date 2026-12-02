# 105c4: same-invocation dependency and object checks

`compare_actual.py` already checks actual input addrsig links and the target's original defined / split undefined / leaf defined metadata; these were not a missing parser feature. Its output is deliberately an incomplete survey, however, and its compilation did not enforce header closure. Conversely `closure.py` checked compilation dependencies but not the actual object contract. The specific gap addressed here is **joining those checks on the exact same six freshly compiled object byte streams**, not re-implementing their parsers. `real_contract_gap.py` captures each object from `closure.compile_object`, matches its hash against the closure receipt, then performs a fail-closed narrow check. `NARROW_CHECK_PASS` is not formal integration approval.

Fresh local run, both manifest C11 and C++ profiles: original addrsig `sh_link=205` / symtab 205 (112 entries), split 204 / 204 (111), leaf 8 / 8 (1). Actual linked identities show one original provider entry removed in split and the leaf provider entry; non-target sequences agree under the existing identity projection. Target validation separately requires exactly one original defined global FUNC, one split global undefined NOTYPE, and one leaf defined global FUNC, with the existing pinned 12-byte reference and target section constraints. Both languages have exactly the two expected type-23, addend-zero incoming relocations at external+8 and state-records-block+6. Numeric indices are this run's observations, not ABI constants.

The tests compile actual C and C++ triples in new temporary directories. They reject actual mutations of addrsig sh_link to zero and target symbol size for each of original/split/leaf, an incoming RELA addend mutation, and a missing leaf. They run in normal and optimized Python; enforcement uses explicit checks, not Python `assert`. Existing tests cover other byte and section-header mutations; these controls are not exhaustive. The checker also reuses selected-section, relocation-header, relocation-row and mapping-ordinal-normalized non-target symbol projections. Mapping ordinal normalization and symbol identity collisions remain limitations, not general linker equivalence.

The local compiler and input hashes, `stdint.h` hash, and depfiles are **local reproducibility/closure evidence**, not trusted provenance. The compiler, its DLLs, environment, Python and loaded local scripts are trusted, not comprehensively pinned or sandboxed. Preflight/compile depfiles and pre/post hashes do not prevent transient concurrent modifications or prove exact read times. The independent leaf's C signature differs from the owner declaration: object symbol/bytes do **not** prove source-language compatibility or runtime ABI. No aggregate/final link, original BIN modification, device execution, whole-image equivalence, or formal source integration is claimed. The addrsig check applies to the three input objects; it does not resolve the known `sh_link=0` aggregate output.

From repository root, on the pinned Windows toolchain:

```text
python -B experiments/v4160-105c4-closure-next/real_contract_gap.py
python -B experiments/v4160-105c4-closure-next/test_real_contract_gap.py
python -B -O experiments/v4160-105c4-closure-next/test_real_contract_gap.py
```

All temporary source, depfile and object outputs are created in a fresh `TemporaryDirectory` and removed afterward. Failure to compile or satisfy the narrow checks produces `INCOMPLETE_FAIL_CLOSED` and a nonzero exit. No output is retained by the scripts.
