# 0x105c4 same-translation-unit type contract

This isolated compile experiment models the pinned owner definition `void tsl9_feature_state_records_provider_105c4(void)` and the pinned candidate `unsigned leaf(const volatile unsigned char *p)`, renamed to the owner symbol. It compiles minimal declarations, not the original translation units. C++ declarations are explicitly `extern "C"` so the experiment tests a single C-linkage entity, not C++ overloading. The actual owner and candidate files are read and hash-checked, never modified.

The complete ordered `queue-consumer-a0-a5` C11 and C++17 flags are read from `src/source-build-manifest.json`; only `-c`, input, `-o`, and output are appended. The manifest, source inputs, and indexed Windows NDK Clang 18.0.2 executable are hash-checked before and after; hashes identify inputs, not provenance, and cannot exclude transient modification. Compilation occurs in a temporary directory with a restricted environment, and the JSON report includes each generated source, full argv, exit status, actual stdout/stderr and object presence. Temporary objects are removed. The compiler's DLLs and environment are not pinned.

Run on Windows with the pinned compiler (no fallback):

```text
python -B experiments/v4160-105c4-type-contract-next/probe.py
python -B experiments/v4160-105c4-type-contract-next/test_probe.py
python -OB experiments/v4160-105c4-type-contract-next/test_probe.py
```

One local run: both languages reject owner/candidate declarations in either order, as well as isolated return-only and parameter-only differences; duplicate owner and duplicate candidate declarations compile successfully. Clang C reports `error: conflicting types for 'tsl9_feature_state_records_provider_105c4'`; C++ reports that same error for the parameter-only case and `error: functions that differ only in their return type cannot be overloaded` for the other conflicts. The latter diagnostic is Clang's wording even for the combined mismatch; it is not a claim that only the return type differs. Every rejection is required to include the previous-declaration note and both source locations. Negative tests reject unrelated compiler failures, false successes, missing objects, and a bad pin. The two test commands each passed three tests locally.

This does not independently test separate-object linkage and makes no claim about link-time type checking, runtime ABI, caller correctness, binary equivalence, target execution or integration. No firmware BIN is read or changed.
