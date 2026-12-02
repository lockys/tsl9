# D4E0 split: raw symbol inventory

The probe compiles the pinned original and locally split source in C and C++ in one temporary session. It inventories the raw ELF32 section symbol table from each actual object, preserving entry order, indices, names (byte-preserving Latin-1), raw fields and referenced section names. Inventories are published only after input and snapshot posthash checks. Extended section indices are unsupported and rejected; undefined, absolute and common symbols have no section name.

This is an inventory, **not a symbol comparison or a claim of symbol equality**. There is **no relocation parsing**. The inherited allocated-section checks do not establish linking, source-to-image equivalence, target execution or hardware behavior. Global `passed` remains false; `local_checks_passed` only describes the local checks. The source includes inline assembly and is not pure C.

Run `python test_probe.py` and `python -O test_probe.py` to compile fresh objects and exercise exact-error mutations. The pinned Windows NDK and project inputs are required. The probe writes only to temporary directories; it does not write target hardware, `src`, or prior experiments.
