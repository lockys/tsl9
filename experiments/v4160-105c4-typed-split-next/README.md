# Fresh 105c4 typed split observation

Run from the repository root on the pinned Windows NDK host:

```
python -B experiments/v4160-105c4-typed-split-next/probe.py
python -B -m unittest discover -s experiments/v4160-105c4-typed-split-next -v
python -OB -m unittest discover -s experiments/v4160-105c4-typed-split-next -v
```

On this host both test invocations passed. The experiment compiles fresh pinned original, old-declaration split, typed split, separately renamed candidate, and changed-predicate candidate in C11 and C++17 using the historical compile flags. Temporary inputs and output objects are removed after use. Inputs are checked before and after; owner/header dependency sets are checked. The exact original definition is replaced once, without altering the repository source. No BIN is read or written and no hardware is accessed.

The typed declaration uses `ENTRY unsigned tsl9_feature_state_records_provider_105c4(const volatile unsigned char *);`; the owner's existing `ENTRY` supplies `extern "C"` in C++ and nothing in C. The design's literal `extern "C"` followed by `extern unsigned ...` is rejected by this compiler under `-Werror` as duplicate extern in C++, so that literal spelling is **not** what passed. There is no `noreturn` on the new declaration.

Both languages: non-target allocated section contents and selected metadata match original for both splits; the original target and candidate bytes are `034535007115133515008280`. Candidate target metadata and split undefined target metadata are checked. Projected owner symbol and relocation lists match (253 and 115 entries): section indices are resolved to names, target definition/undefined transition is normalized, target-section symbols and target-section relocations are excluded, and local `$x.N`/`$d.N` mapping-symbol numbers are normalized. The two HI20 references are at `.text.tsl9_feature_external_10944`+8 and `.text.tsl9_feature_state_records_block_10bde`+6 (1094c and 10be4); each has an adjacent LO12_I anchored back to its HI20. All other projected relocation tuples include section, offset, type, resolved symbol metadata and addend. Sorting preserves duplicate entries but not table order.

Controls: a conflicting same-TU declaration fails in each language; changing candidate `== 4` to `== 5` changes its target bytes to `034535006d15133515008280` and is rejected by the same candidate acceptance check. A non-target section byte mutation and one HI20 symbol-index mutation are rejected by the same complete owner acceptance checks used for the unmodified objects. These are targeted controls, not an exhaustive parser audit. Tests inject helper-load, pin, compiler, dependency, malformed-object and comparison failures, checking structured `passed: false` output and a nonzero CLI exit in normal and optimized Python.

Each mode reports SHA-256 hashes for all five freshly compiled objects and the split comparison outcomes, together with successful projection and target-check outcomes. Hashes identify the temporary artifacts; they do not imply whole-ELF equality. Helper-load failures are also returned as structured JSON failures.

**Boundaries:** This is a bounded projection, not whole ELF equality: symbol/section indices, mapping suffixes, relocation ordering, target-section local symbols/relocations, nonallocated sections and addrsig are not compared as raw metadata. No link is attempted; no strict unresolved-symbol or linked-image claim is made. It does not establish all callers, C ABI compatibility, original source prototype, pointer validity, runtime behavior, or firmware equivalence. Existing parser/helpers are reused, not independently verified here. A pass means only the checks described above passed for these pinned inputs and toolchain.
