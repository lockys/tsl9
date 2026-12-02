# Offline response → dispatcher entry composition

`model.compose` runs the existing selected-instruction response model with its default original-image SHA-256 pin (`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`), then only on its `0x12a08` exit calls the actual `experiments/v4160-record-dispatch-entry-next/entry.c` compiled as a host DLL. The C callback applies ordered little-endian stores to the **same returned sparse byte map**, with 32-bit address wrapping. Stores create bytes; reads in the response model fail on unmapped bytes. The response result's memory is consequently also the post-entry map; its `writes` ledger remains response-only. `entry.pre_entry_memory` is a copy taken just before the entry call, not the post-entry map. Caller input maps are not mutated. Ordinary Python exceptions in the entry store callback are recorded and re-raised after C returns, and subsequent store callbacks do nothing. A failed store can have partially modified the returned map before the exception; no rollback or hardware fault behavior is modeled.

Entry state comes exclusively from the returned response registers, including provider-edited SP and s0, and its returned PC. `s0` must exist at the accepted boundary; the provider can add or remove it, and the missing-s0 error occurs only after the provider has run, so external provider side effects cannot be rolled back. Rejection returns without invoking entry. The C output contains the changed entry registers plus other response registers, PC, ordered entry store events and memory. No extra hash override is exposed.

`test_composition.py` uses the established MSVC/ctypes compiler helper, compiling the original C source in a temporary directory. Independent explicit expected register, event and byte-map values test provider SP/s0/argument changes, provider writes overwritten by response or entry, entry aliasing the original discriminator, wrapping, rejection, missing reads, stores to initially unmapped bytes, missing s0 and image pin failure. Run from the repository root:

```
python experiments/v4160-response-dispatch-entry-next/test_composition.py
python -O experiments/v4160-response-dispatch-entry-next/test_composition.py
```

`compose` accepts an arbitrary caller-supplied entry function and does not authenticate it: its provenance and correctness are caller preconditions. The test freshly compiles the specified C and compares one composition with the neighboring pinned entry decoder/oracle; a wrong-entry negative control demonstrates that this check, not `compose` itself, detects substitution. Code is fixed separately from synthetic memory: even if a synthetic write aliases an instruction address, it does not change the executed image or C function.

This is a composition of two bounded models with a synthetic returning provider; it is not a continuous CPU execution, a claim of an ABI-preserving provider, or evidence of device behavior. The C entry stops at `0x81aa`; no dispatcher body or return is executed.
