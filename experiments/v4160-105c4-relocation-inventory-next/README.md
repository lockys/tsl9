# 0x105c4 static relocation inventory

This is an independent per-snapshot counter inventory, **not a comparator**. Run from this directory:

```
python -B -m unittest
python -B -O -m unittest
python -B inventory.py
python -B -O inventory.py
```

It reads only the four fixed original/split snapshots in the preceding diagnostic's `run-xguskl1b` and the reviewed `owner-symbol-reloc-next/check.py` decoder. Each read is capped at 1 MiB plus one byte and checked against a fixed SHA-256 before decode; the helper's verified bytes are compiled and executed directly, not re-opened. All four snapshots are verified before any decode. Errors are generic and stdout contains only fixed snapshot labels and numeric counts. Hash pins identify bytes, not trust or provenance; bounded reads are not a filesystem sandbox.

The helper's `check_envelope` returns a **count**, not section metadata. After validation, this script reads the section headers from the validated table and also calls the helper's full decoder. Duplicate names are counted by multiplicity without exposing names; null means entry zero of each symbol table, not every empty name. `symbol_special_indexes` includes undefined index 0 and all accepted reserved indexes. Provider source means the RELA `sh_info` source section; provider target means the linked target symbol's section index. Provider-target maps group by numeric source section type, separately for STT_SECTION (3) and all other symbol types; empty maps mean zero records. `relocations_to_undefined_symbol` counts all targets with SHN_UNDEF (0), including null-symbol references, separately from provider targets. These are record counts, not interpreted relocation effects. Section and symbol counts include null entries. Raw binding, type, other, section type, special index and RELA type numbers are retained as counter keys. No symbol names or unknown section names are emitted.

## Observed on the pinned bytes

Each original snapshot has 206 sections, one symbol table with 255 symbols and 86 RELA sections with 115 entries. Each split snapshot has 205 sections, one symbol table with 254 symbols and 86 RELA sections with 115 entries. Each has one null symbol, no unnamed non-null symbols, duplicate section-name groups or null-symbol relocation references. Each original contains one provider section, zero relocations sourced there and two whose linked target symbol is defined there. Each split has no such section and consequently zero source/target counts. For each original, both provider-target records originate in SHT_PROGBITS (1) and target non-STT_SECTION symbols; neither targets STT_SECTION. The split provider-target maps are empty. Undefined-target record counts are 19 for each original and 21 for each split; these counts are not specifically provider references. The emitted numeric maps give the complete observed categories, including other bytes and special indexes. These statements are snapshot observations, not evidence that relocations correspond across files.

The following numeric distributions were independently read using the test's minimal `struct` ELF32 little-endian reader. Original columns describe each original label; split columns describe each split label. Keys and values are numeric category and record count, respectively.

| Distribution | Original | Split |
|---|---|---|
| section_types | {0: 1, 1: 115, 2: 1, 3: 1, 4: 86, 1879002115: 1, 1879048195: 1} | {0: 1, 1: 114, 2: 1, 3: 1, 4: 86, 1879002115: 1, 1879048195: 1} |
| symbol_bindings | {0: 132, 1: 123} | {0: 131, 1: 123} |
| symbol_types | {0: 142, 2: 112, 4: 1} | {0: 142, 2: 111, 4: 1} |
| symbol_other_bytes | {0: 255} | {0: 254} |
| symbol_special_indexes | {0: 12, 65521: 1} | {0: 13, 65521: 1} |
| rela_types | {16: 14, 17: 20, 23: 16, 24: 16, 44: 35, 45: 14} | {16: 14, 17: 20, 23: 16, 24: 16, 44: 35, 45: 14} |

Tests independently pin each present snapshot before skipping for missing files, and compare all six full maps from both the direct reader and inventory output against the fixed maps above. They mutate each fixed and synthetic distribution to verify mismatch detection. The direct reader assumes this limited layout and is not a general ELF validator; the mutations test the comparison, not every possible malformed input.

The four fixed labels have only two distinct SHA-256 pins: C original and C++ original each use `a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a`; C split and C++ split each use `811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5`. They are inventoried under all four labels; matching pins are not independent evidence of separate compiler runs or provenance.

## Limits and unverified

The reviewed decoder accepts a bounded ELF32 little-endian RISC-V ET_REL subset; it rejects REL, extended section indices, unsupported special indices, malformed strings, and several other valid-but-unsupported forms. It imposes aggregate symbol, relocation, string and name-scan limits. It does not interpret relocation width or semantics, `.llvm_addrsig`, symbol value extents, linking or runtime behavior. Metadata and counts cannot establish object, ABI or BIN equivalence, integration, historical provenance, or provider correctness. No target was installed, executed, emulated or flashed. Synthetic tests exercise empty non-null versus null, reserved indexes, duplicate names, both provider directions, both target-symbol classes, source types, malformed data, pins and bounded reads. Actual-file tests skip explicitly if any ignored snapshot is missing, after validating every present snapshot; nonregular or inaccessible paths and other verification failures remain errors. Strict JSON schema checks enforce fixed keys and numeric counters on both synthetic and actual output.
