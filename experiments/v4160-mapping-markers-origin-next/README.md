# RISC-V mapping markers: bounded object experiment

Offline synthetic inputs only; no device, project source, firmware BIN, formal gate, or section deletion. `probe.py` compiles real C and assembly objects with the pinned NDK Clang 18 and links with pinned LLD `-r --no-relax`, using the RISC-V target/ABI flags from `scripts/build-v4160-source-candidate.py`. The historical `receipt.json` records tool/source/object hashes, actual commands, section bytes, symtab indices and fields, and relocation references. Temporary command paths in the receipt no longer exist. Tool hashes are checked before and after, not continuously; this is not a tool trust proof. ELF decoding reuses the bounded decoder in `experiments/v4160-d472-mapping-symbol-diagnostic-local/diagnostic.py`, pinned by SHA-256 in `probe.py`; it is not an independent verification or general ELF validator. The historical receipt did not record a decoder hash, so the pin identifies the current decoder, not the historical one. Tests compare its fresh decoded section/symbol/relocation projection with the historical receipt, excluding temporary paths and object hashes.

Run from the repository root (redirect fresh output elsewhere to retain the historical receipt):

```
python -B experiments/v4160-mapping-markers-origin-next/probe.py
python -B experiments/v4160-mapping-markers-origin-next/test_probe.py
python -B -O experiments/v4160-mapping-markers-origin-next/test_probe.py
```

## Observations from receipt

* Input `base`: index 3 `$d.1` belongs to `.comment`, index 4 `$d.2` to `.riscv.attributes`. Input `tiny`: indices 2, 3, 4 are respectively `.tiny`, `.comment`, `.riscv.attributes`. These are real input symtab rows, not synthesized name projections.
* One-object output: index 3 `$d.1` belongs to `.comment`, index 4 `$d.2` is ABS. Two-object output: `.comment` indices 3 and 9, ABS indices 4 and 10, plus `.tiny` index 8. Both input comments are 159 bytes; output comment is also 159 bytes, with both comment rows value 0. Each listed mapping row has value/size/info/other 0, local NOTYPE/default visibility, and no referencing relocations. ABS is section index 65521; it is not a valid ordinary section owner.
* Reversing input order retains two comment and two ABS rows, at different indices. The mixed instruction/data control has a real in-text `$d.1` at value 2 in input and output; those markers must not be conflated with metadata markers.
* Assembly-generated objects have `.riscv.attributes` but no `.comment`. Their one- and two-object links still have one and two ABS `$d` rows respectively. Changing one actual input architecture to `rv32i` changes its attribute bytes/size (41 to 26); the two-object output still has two ABS rows. The mixed C/assembly control has one comment row and two ABS rows. These observations support an association of input attribute markers with the ABS rows in this toolchain, independent of `.comment`, but do not prove symbol lineage or linker internals.
* We could not produce an attribute-free input using the attempted Clang `-mno-riscv-attribute` (unsupported); assembly also emitted attributes. `compiler-control.json` records a subsequent reproduction with arguments, exit status and diagnostic; its temporary paths are no longer present. This failure does not prove an attribute-free input is impossible. Thus absence of attributes has **not** been isolated or tested. No conclusion about all linkers, binaries, retained-symbol equivalence, or firmware behavior follows.

Tests compare multisets of input and output marker names and fields (including duplicates, not individual lineage), check observed ownership, metadata, in-text and architecture/comment controls, and exercise deliberate in-memory negative mutations. They are version-specific observational checks, not a replacement for any formal gate.
