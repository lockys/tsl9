# 105c4 historical relocation observation

Offline only. `python -B experiments/v4160-105c4-reloc-normalization-turn/observe.py` and `python -B -O experiments/v4160-105c4-reloc-normalization-turn/observe.py` print JSON and **always exit 1**, with global `passed: false`. `historical_observation` only indicates the bounded historical checks and in-memory mutation controls completed. No build scripts, compiler, target or hardware are run, and no `src` files are written.

The locally measured receipt SHA-256 is pinned in the observer. It reads the receipt once, parses those same verified bytes, reads each historical object once, verifies each against that receipt, and parses those same verified object bytes. The pin is a local regression anchor, not independent authentication of historical build provenance. Receipt claims are not execution evidence. No files are written by the observer. The parser is deliberately limited to ELF32 little-endian RISC-V ET_REL section headers, one SYMTAB and RELA records; it is not a general ELF validator or linker.

Both historical C and C++ objects have SHA-256 `f777d0ba792de8c8c20767a2940bd3d16ecf03bbe47da8b1c1cdc95841eb1f07` and compare byte-for-byte equal. The result is one structural observation with two receipt entries, not two independent provenance proofs. Target symbol index 145 is GLOBAL/FUNC, value 0, size 12, section 25 `.text.tsl9_feature_state_records_provider_105c4`, PROGBITS flags 6 (ALLOC|EXECINSTR).

| Historical caller coordinate (prior image mapping, not an ELF address) | Relocated section | HI20 section offset / type / addend | Local LO12 anchor |
|---|---|---|---|
| 1094c | `.text.tsl9_feature_external_10944` | 0x8 / R_RISCV_PCREL_HI20 (23) / 0 | offset 0xc, R_RISCV_PCREL_LO12_I (24), addend 0, local symbol 62 `.Lfeature_state_records_literal_1094c`, same section, value 0x8 |
| 10be4 | `.text.tsl9_feature_state_records_block_10bde` | 0x6 / R_RISCV_PCREL_HI20 (23) / 0 | offset 0xa, R_RISCV_PCREL_LO12_I (24), addend 0, local symbol 122 `.Lfeature_state_records_literal_10be4`, same section, value 0x6 |

Both HI20 references use target index 145. Anchor matching checks section, local binding, symbol type and value against the HI20 location, LO relocation type, name and addend; it does not establish instruction semantics or link results. The exact expected reference/anchor signature is guarded. Direct mutations to the first target relocation's symbol index and addend, target section flags, and target symbol name index (missing target) are each checked against the same parser and guard, entirely in memory. Each is rejected in normal and optimized Python. These controls cover only those mutations.

No target extern split transformed object was supplied or compared. There is **no normalized transformed-object, linker, source-to-image, runtime or equivalence claim**; caller coordinates are contextual labels from the prior static image observation, not derived addresses in ET_REL.
