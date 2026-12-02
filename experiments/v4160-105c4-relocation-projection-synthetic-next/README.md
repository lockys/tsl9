# Synthetic relocation projection (incomplete)

This standalone experiment compares **synthetic in-memory records only**. It is not an ELF parser and does not read object files. Section identity is its unique, nonempty name; duplicate names are rejected even for unused sections. Records project to a multiset of source section name, relocation offset, type, signed addend, and full target identity: name, binding, symbol kind, visibility, other, defined/undefined location including section name and value, and size. Consequently local mapping labels retain kind, section and value rather than table index. Index and record reordering are immaterial; duplicate relocations are not.

The sole controlled exception is the exact symbol `tsl9_feature_state_records_provider_105c4`: original GLOBAL DEFAULT FUNC in `.text.tsl9_feature_state_records_provider_105c4`, value 0, size 12, other 0; split GLOBAL DEFAULT NOTYPE undefined, value 0, size 0, other 0. A reference to it is normalized only for type 23 and addend 0. Relocation source offsets remain compared normally (they are not required to be zero). All other symbols retain their complete identities. The model validates indices, bounds and every supplied record, including unused symbols; only named sections/symbols, defined or undefined symbols and the six explicitly listed relocation types are supported. Absolute/common/special section indices, unnamed symbols, other relocation kinds and nonzero `other` are unsupported and rejected. Invalid inputs raise `ValueError`; valid differing projections return `False`.

Inputs must be trusted, prebounded Python synthetic records: callers are responsible for limiting table sizes, string lengths, and integer magnitudes before calling. This experiment imposes no resource limits and is not security validation or a sandbox for untrusted inputs.

Run from this directory with Python 3.10+:

```
python -B -m unittest -v
python -B -O -m unittest -v
```

Tests use invented records only. This is incomplete groundwork for formal pure C reconstruction: no real object comparison, ABI equivalence, instruction or section-byte validation, linker semantics, or full BIN equivalence is established. No target execution, emulation, installation, or flashing is involved.
