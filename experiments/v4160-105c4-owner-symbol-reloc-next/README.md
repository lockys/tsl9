# Owner symbol/RELA bounded diagnostics

`check.py` validates the pinned prior C and C++ original/split snapshots and decodes ELF32 little-endian RISC-V ET_REL section, SHT_SYMTAB and SHT_RELA records. `decode(data)` returns ordered lists with table and entry indexes, retaining duplicate aliases and relocations; relocation targets include the exact linked symbol record. Names must be bounded, NUL-terminated UTF-8; arbitrary non-UTF-8 ELF names are unsupported. Numeric types, bindings and special section indexes remain uninterpreted. REL, SHN_XINDEX and SHT_SYMTAB_SHNDX fail closed. Relocation source must be PROGBITS or NOBITS and its offset must lie within that section; relocation width and machine-specific semantics are not checked. Symbol values/sizes are reported, not used to prove section extents. Other section types, including `.llvm_addrsig`, are not semantically decoded.

Section alignment must be zero or a power of two, and section addresses and file offsets (including NOBITS offsets) must be aligned. Aggregate limits are 100,000 symbols, 100,000 RELA entries, 4 MiB of decoded UTF-8 name bytes, 8 MiB of name-search bytes (including each terminating NUL), and 4 MiB of string-table section bytes. Name and search budgets count every occurrence, including duplicates and section names; each search is bounded by the remaining budgets and its table. String tables are referenced by offsets without copying, and charged once per distinct section index, including the section-name table; distinct overlapping sections are charged separately. The ELF section count is below 0xff00. Inputs exceeding these limits are unsupported, including otherwise valid large objects. `main()` reads at most 1,048,577 bytes per snapshot in one bounded stream read and rejects snapshots exceeding 1 MiB (1,048,576 bytes) before hashing or decoding. `decode(data)` receives an already-loaded input and does not enforce this snapshot cap. File access errors report only the snapshot basename and exception category. These limits are not a sandbox: they do not prevent blocking or other filesystem side effects.

Parser tests generate their own aligned synthetic ELF. The snapshot integration test and standalone snapshot check require the four pinned files from the prior diagnostic.

Run from this directory:

```
python -B -m unittest
python -B -O -m unittest
python -B check.py
```

Observed with pinned snapshots: C original 206 sections / 255 symbols / 115 RELA; C split 205 / 254 / 115; C++ original 206 / 255 / 115; C++ split 205 / 254 / 115. The C and C++ original hashes match each other, as do the split hashes; the pins were recorded in the prior diagnostic. Counts include null symbols. Synthetic tests cover aliases, signed addends, bounds, links, entry sizes, names, source and indexes, including the local boundary and unsupported REL/XINDEX. Existing envelope tests also run.

This is a decoder, not an object comparison or equivalence gate. It does not resolve cross-object section or symbol identity, alias meaning, relocation semantics, or address-significance data. No ABI, integration, or full BIN equivalence is claimed. No installation, target execution, emulation or flashing was performed.
