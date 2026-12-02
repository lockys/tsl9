# Remaining original-image carriers

**No blocking finding for this file-fidelity proposal.** The exact difference between the current681 admitted allocations and the original ID2966 image is **95 bytes in10 spans**. All can be retained as explicitly opaque original-image carriers without overlapping old storage, adding source-exterior bytes, creating semantic relocations or defining any original canonical address/function. The current sole resident UND and all runtime/ABI unknowns remain open.

`proposal.json` supplies the requested section descriptors: `.rodata.tsl9v4160.image_only_<VA>`, separate `__tsl9v4160_image_only_<VA>` OBJECT identity, originalVA/size/raw bytes/SHA256, `kind="opaque-image"`, SHT_PROGBITS, flags2, alignment1. These flags configure a new carrier; they do **not** classify the original bytes as data, prove nonexecutability, or supply an original C object/function type.

| Original interval `[start,end)` | Bytes | Original raw form, not an admission of code/data semantics |
|---|---:|---|
| `8004..8038` | 52 | Twelve4B standard NOP encodings, then EBREAK at8034 |
| `81CA..81DE` | 20 | Decodes as SP−16/saveRA, JAL81B0, reloadRA, multiply a0 by1000, SP+16, RET; actual entry/callability unproved |
| `8446..8448` | 2 | Zero bytes |
| `8496..8498` | 2 | Zero bytes |
| `851E..8520` | 2 | Zero bytes |
| `18630..18638` | 8 | Four distinct2B C.J-to-self encodings |
| `19CA6..19CA8` | 2 | Zero bytes |
| `19D66..19D68` | 2 | Zero bytes |
| `19DD2..19DD4` | 2 | Zero bytes |
| `19DF9..19DFC` | 3 | Zero bytes |

Absence of a demonstrated entry does not establish padding or nonexecutability. The20B decoded fragment and loops remain opaque storage in this proposal. Zero values are retained because they are original file bytes, not because they were inferred to be alignment fill.

The source is exactly76,800 bytes at model `[8000,1AC00)`, SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The current receipt is pinned by `exports/v4160-retained-data-stage.json`, receipt SHA `cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805`. The checker independently verifies the actual C/C++ objects and numeric witnesses:681 allocations,8,280 RELA, sole UND `__tsl9v4160_rom_entry`, and76,705 original-source bytes already represented. Every old non-RAM witness section is checked for exact bytes, VA, size andflags.

`source-proof.json` records each gap's immediately adjacent actual section owners, original16B left/right context (bounded by the original source), raw hashes and focused r2 byte/width-checked decodes. The proposal is the entire95B set difference rather than a selected subset. A host-memory byte assembly of old storage plus the proposed source fragments matches all76,800 original bytes and their original SHA256, with no implicit unowned fill. This is a set/byte completeness proof; no new linker output, BIN, flash image or OTA result has been generated.

Fourteen proposal counterfixtures are rejected: omitted span, old overlap, source-exterior address, changed byte, wrong size, duplicate span, executable flags, genericRO misclassification, altered alignment, FUNC promotion, original canonical definition, extra relocation, dummy missing dependency and false canonical alias. These are proposal/byte-set counterfixtures, not claimed new ELF integration tests.

A future native integration must independently retain all old actual sections/symbol occurrences/RELA and their strict resident failure, verify new carrier OBJECT fields and bytes, and recompute the complete source union. It must continue to distinguish file fidelity from source-exterior read obligations, physical memory, original C/IRQ/callback/resident ABI and executable firmware readiness. This proposal requires no such unknown to be relabeled as proved.

Read-only replay from the workspace root:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-image-fidelity-2026-10-21/residual-source/check-source.py --check
```

The replay uses pinned local source/current artifacts and existing r2 only. No target execution/emulation, network, hardware, native generation, ROOT/D modification or burnable file output occurs. This scope stops writing after its seal/readback.
