# Strict local addrsig identity adapter

`adapter.identities(parsed)` consumes the output of the prior experiment's `inspect` for an ELF32 little-endian RISC-V ET_REL. It returns immutable `(sha256, symtab_index, symbol_index, metadata)` tuples in addrsig order, or raises `ValueError`. Metadata includes name, value, size, binding, type, other, section index and section name. Equal complete metadata for multiple table entries is rejected for a referenced symbol, even if the index differs. Duplicate names with different complete metadata are not conflated. Object hash and table/index deliberately scope identities to one object: these are **not** cross-object remapping keys.

Only an actual, nonzero symtab link is accepted; an unlinked numeric lookup is never an identity. Raw ULEB32 is decoded again and checked against the entries and full table. The adapter requires internally consistent parsed metadata, but does not authenticate a supplied dictionary or reconstruct ELF bytes; callers must obtain it directly from trusted `inspect`, which checks ET_REL identity. SHA-256 is the parser's claim, not independently verified here. Unsupported/missing metadata is rejected. Empty addrsig is accepted only after inventory checks.

Tests use synthetic parsed fixtures and synthetic ELF32 bytes passed directly through the prior `inspect`, without target execution or invoking a linker:

```
python -B experiments/v4160-105c4-addrsig-strict-local/test_adapter.py
python -OB experiments/v4160-105c4-addrsig-strict-local/test_adapter.py
```

These tests exercise the parser-to-adapter boundary, not arbitrary ELF validity, linker semantics, or cross-object equivalence. The parser rejects out-of-range indices and malformed ULEB before the adapter sees them; it accepts noncanonical ULEB encodings, which this adapter also accepts. The tests cannot establish how a linker treats an addrsig with `sh_link=0`; this adapter rejects it. Candidate checks verify the relevant parsed field types and equality, not authenticity of caller-supplied metadata.
