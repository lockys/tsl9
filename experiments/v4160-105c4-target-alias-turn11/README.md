# Target alias observation — unapproved

This is an offline observation of freshly compiled ELF32 RISC-V relocatable objects, not an equivalence proof. `target_alias_status` is always `unapproved` and each mode's `target_alias_observation.passed` is false. Its separately nested `raw_observation` reports the local guard's observations only. Neither that guard nor the existing eight mutation examples constitutes an approved mutation suite. Symbol equivalence, all-relocation equivalence, linking, execution and hardware behavior remain unproved. No source or target artifacts are modified.

## Negative matrix coverage and remaining gaps

`test_observe.py` compiles real original and split objects in C and C++. Before this extension it covered target section type/flags/size/alignment and the eight original-only mutations (mapping name, type, other, size, value, count, binding, and extra named member); it did not independently cover the following:

* Target symbol binding, type, full `other`, size and value, separately on original and split: now tested with exact error lists for both modes. Binding changes global to weak, avoiding the ELF local-boundary rejection.
* Extra incoming target relocation: now tested separately by repointing an existing other entry and by appending a true duplicate to a relocated RELA section, on both sides and both modes. The latter checks the relocation count increased. Both assert the exact guard error.
* Original section member at offset +2: now tested with exact mapping-value error. This is a repointed existing mapping symbol, not a newly inserted named alias.
* Split target-section injection: now tested by renaming an existing section using an extended string table, with exact error. This is not a newly appended section header.
* Input posthash mismatch: now mocked after actual compilation, asserting no modes or alias results leak and status remains unapproved.

The matrix is **not complete**: it does not insert a new symbol for an offset +2 named alias, append a new section header to split, exhaust other symbol/section encodings, or prove coverage of all malformed ELF cases. The append-relocation test relocates the RELA payload to EOF rather than inserting bytes in place. Existing mutation helper accepts containment of an error rather than exact error lists. These limitations deliberately prevent approval; no claim is made that a complete mutation suite passed.

Run `python test_observe.py` and `python -O test_observe.py` from this directory (requires the pinned local NDK and project inputs). `observe.py` intentionally exits nonzero because the overall proof remains unapproved.
