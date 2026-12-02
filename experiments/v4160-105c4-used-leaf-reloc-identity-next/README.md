# Selected relocation definition identity (offline)

This is a new, isolated analysis of the existing successful `run-oejyaetb` and `run-upq1qo0p` artifacts, not a rebuild. `pins.json` records SHA-256 of the two receipts, layout scripts, four input objects and two linked ELFs per run, and the two parser sources. The probe verifies pins before parsing and rechecks the same bytes afterwards. Pins are local observations, not authenticated provenance; parser code is loaded from the pinned source, not an independently validated ELF implementation. No old artifacts or receipts are modified.

For each original and split link, the probe inventories selected-section RELA sites and requires exactly the nine explicit site/type pairs. Each relocation is followed through its own relocation section's `sh_link` and symbol index. The input reference metadata is checked; a global undefined reference is accepted only in the exact observed form and only where a unique defined global in the selected inputs has the expected owner and metadata. Locals must directly refer to their own object. Definitions must have the exact expected section, binding, type, visibility, size and offset, be in bounds, and not use undefined, absolute, common or other special section indices. The pinned layout and linked symbol table provide corroborating output-section and value evidence; a name match alone does not establish the input definition. The one split provider definition is in `used.o`, not `split.o`; 1083c is supplied by `callback.o` in both cases. These documented undefined input references are not undefined resolved definitions.

Results, identical in both runs and both original/split cases:

| Selected relocation sites | Resolved symbol S |
|---|---:|
| 10944+8, 10bde+6 | provider_105c4 = 0x105c4 |
| 10944+12 | local literal_1094c = 0x1094c |
| 10944+18 | external_1083c = 0x1083c |
| 10bbe+0 | provider_107c6 = 0x107c6 |
| 10bde+10 | local literal_10be4 = 0x10be4 |
| 10bde+24 | block_10bbe = 0x10bbe |
| 105d0+4 | block_105e8 = 0x105e8 |
| 105e8+2 | block_105e4 = 0x105e4 |

All explicit addends are zero. `S` is the linked symbol value, **not** a claim that every relocation encoding has been independently evaluated: in particular the RISC-V PC-relative low relocations refer to local HI-site labels, not directly to the provider. This analysis does not prove linker internals, relocation arithmetic, instruction semantics, all symbols or all input sections. The pinned linker script and actual output metadata are supporting evidence for the selected mapping, not a general proof against maliciously forged ELF inputs. The section-type allowlist and parser coverage have the limitations documented in the predecessor README; the coverage check is confined to selected section names and rejects unknown selected sites, not arbitrary content disguised as an allowed section type. SHA snapshots are sequential, not atomic; `pins.json` and the probe itself are not independently authenticated.

The predecessor's reference comparison assumes **PC = 0x8000 + file offset**. No ABI, full-image, reachability, execution, or runtime-equivalence claim is made. No installation, target execution, emulation or flashing is performed.

`normal.json` and `optimized.json` are detailed output receipts. Reproduce with:

```
python -B experiments/v4160-105c4-used-leaf-reloc-identity-next/probe.py
python -B -O experiments/v4160-105c4-used-leaf-reloc-identity-next/probe.py
```

Both modes passed. The original receipts remain historical; the earlier review outputs are `review-d44cb9e1-normal.json` and `review-d44cb9e1-optimized.json`. The follow-up outputs are `review-36e13303-v2-normal.json` and `review-36e13303-v2-optimized.json`. The current probe inventories exact selected input section names, unique indexes and expected object owners, rejecting additional same-suffix `.text.` shadow sections even without relocations. It checks unique local symbol identities and reference indexes. For each run and case, global-symbol controls for `provider_105c4` and `external_1083c` independently add a defined duplicate in a synthetic non-reference unit, remove the definition, or move it to that wrong owner. The synthetic unit permits a distinct non-reference object even in the two-unit original case. Each control checks the resulting defined-unit set and per-unit name uniqueness, then requires the exact `definition multiplicity/owner` rejection. Local HI label duplicate, undefined and same-suffix shadow controls require their respective exact identity or inventory rejection through `verify`; the wrong-owner predicate is tested directly as described below. Other controls reject changed definition name, special section index, binding, value, size, visibility, reference name, a missing relocation, and changed linked symbol value. These are targeted negatives, not exhaustive malformed-ELF tests. The analysis uses no assertions, so optimized Python does not remove checks. Failure exits nonzero; successful status is explicitly `SELECTED_ONLY`.

**Evidence limits:** output section address, size and symbol metadata are corroboration only: they do not independently establish which exact input section contributed the output, and no linker map is invented. The input inventory and symbol resolution are separate observations, not proof of linker internals. Parser source is compiled and executed directly from verified source bytes, avoiding stale bytecode. Receipt, object and linked ELF parsing now consume those same verified in-memory bytes; all pinned files are also rechecked afterwards. Initial reads are sequential rather than an atomic multi-file snapshot, and final rechecks cannot rule out transient changes. The upstream receipts and layout scripts may contain machine-specific private absolute paths; they are retained unmodified, not suitable for public redistribution without review. Paths and pins do not authenticate provenance.

The local wrong-owner control calls `local_identity` directly after constructing a single definition in another object; it checks the precise owner error. It does not demonstrate that the same mutated object reaches that error through `verify`: its earlier reference-name/index guard would reject it first. The review receipts named above predate this direct predicate control and are not evidence that it received independent review. The pinned linker script accompanies the evidence; this probe hashes it but does not parse or independently verify its directives. Mapping checks use linked ELF metadata and hard-coded expected values.
