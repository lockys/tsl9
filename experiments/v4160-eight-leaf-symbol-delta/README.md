# 7→8 symbol/relocation inventory — INCOMPLETE, NOT APPROVED

This is an observation, **not** an acceptance policy or approved expectation. Four existing seven/eight ET_REL pairs are read without rebuilding or touching hardware. `audit.py` pins the prior inventory loader (`8b2582cde55949ca3bce35b5bb7109f4a20c1390b46c6e2ecf050e8b92315329`), which pins the identity code and eight input object hashes; its inherited loader pins further sources. These are input/code identity pins, not independent source provenance or a claim of correct compilation. Full per-object pins are in the pinned loader. The two JSON files are observations under normal and `-O`, respectively; both commands deliberately exit 1.

## Semantic identity and observed deltas

Symbol multiset key: `(name, resolved section name or (special, raw shndx), st_value, st_size, binding, type, visibility, st_other)`. `st_value` is a value (section-relative for an ordinary ET_REL definition), **not** an index. Ordinary `st_shndx` is resolved to a section identity, not compared numerically across tables; reserved/undefined indices retain their exact number. Visibility is low two bits of `st_other`; the entire byte is also retained. Multiplicity matters, including repeated unreferenced assembler mapping symbols. Section names must be unique. Raw symbol/table indices are not cross-object identities.

Relocation site key is `(owner section identity, offset, type, addend)`; target identity uses the previous six→seven alias relocation proof's `target_key` and `keys`, including a uniquely resolved referenced symbol in its own symbol table and PC-relative LO→HI pairing. Each target is resolved locally; numeric target indices from different symbol tables are never directly compared. Unlike the prior comparison, this audit excludes only owner `.text.tsl9_state_leaf_entry_10408`, not the old D754 leaf sections. A duplicate semantic target is rejected, while duplicate unreferenced symbols are inventoried as a multiset. Full symbol inventory includes the changed 10408 section and declarations: do not treat its declaration effects as nonexistent.

| pair | symbols seven→eight | symbol entries removed / added | non-10408 relocation records seven→eight | relocation delta |
|---|---:|---:|---:|---:|
| alias C | 19707→19711 | 4 / 8 | 5310→5310 | none |
| alias C++ | 19729→19733 | 4 / 8 | 5333→5333 | none |
| unplaced C | 19707→19711 | 4 / 8 | 5310→5310 | none |
| unplaced C++ | 19729→19733 | 4 / 8 | 5333→5333 | none |

See `inventory.json` for the actual entries (including changed file/mapping symbols, leaf size and hidden undefined witness); these are objective differences, not a same-batch allowance. The declared witness and mapping symbols may be consequences of adding a translation unit, but this inventory alone cannot establish an independent expected list. Relocations *in* 10408 are excluded here and are covered separately by `v4160-eight-leaf-10408-reloc-proof`; raw nonleaf executable section comparison is separate in `v4160-eight-leaf-nonleaf-section-proof`.

## Feasibility / limitations

A safe acceptance policy would need an independently authored, pinned expectation describing permitted exact multiset deltas and declaration/translation-unit attribution, plus strict format and section/relocation validation, target uniqueness and independent review. No such expectation is provided here: **fail closed**. The imported snapshot accepts only the formats it happens to parse; this diagnostic does not enforce all bounds, RISC-V relocation types, REL/RELR rejection, ELF section metadata or bytes, linker semantics, final image, and does not establish correct 10408 behavior or completeness of source provenance. The preceding alias proof includes extra type and section checks not reproduced here; reusing its `keys` is not a rerun of its complete proof. No overall equivalence, approval or flashability is asserted.

```
python -B experiments/v4160-eight-leaf-symbol-delta/audit.py
python -O -B experiments/v4160-eight-leaf-symbol-delta/audit.py
python -B experiments/v4160-eight-leaf-symbol-delta/test_audit.py
python -O -B experiments/v4160-eight-leaf-symbol-delta/test_audit.py
```

Both inventory commands exit 1 intentionally; three byte-mutation tests pass in both modes. Tests bypass input pins by passing mutated actual ELF bytes directly: duplicate referenced symbol via expanded symbol table, changed target shndx, relocation offset/addend/target index. They establish visibility or ambiguity rejection, **not** a complete mutation matrix or acceptance guard: the test deliberately accepts either a reported delta or a parser error, and does not independently validate every error reason. Extra distinct symbol, duplicate unreferenced symbol, malformed section index and unique alternate target need further isolated tests before a policy can be trusted.
