# Selected v4.1.60 instruction targets

This offline decoder reads the SHA-256-pinned 76,800-byte decoded BIN and assumes `PC = 0x8000 + file offset`. It decodes immediate fields at seven selected instruction sites, checks opcodes, and checks register continuity for two AUIPC/ADDI pairs. It does not read linked ELF files or prove relocation identity, reachability, runtime behavior, ABI, or full-image reconstruction. Expected sites and target addresses are fixed from the preceding selected relocation analysis; the pin identifies bytes, not provenance.

| PC | Instruction | Decoded target |
|---|---|---|
| 0x1094c, 0x10be4 | AUIPC/ADDI pairs | 0x105c4 |
| 0x10956 | JAL | 0x1083c |
| 0x10bbe | JAL | 0x107c6 |
| 0x10bf6 | C.J | 0x10bbe |
| 0x105d4 | C.BNEZ | 0x105e8 |
| 0x105ea | C.J | 0x105e4 |

Each case flips one immediate bit and requires the decoded destination to change. The mutations are in-memory decoder controls, not actual mutated ELF relocation or execution tests. The paired ADDI results are calculated addresses, not by themselves evidence of a call. The preceding experiment compared selected linked section bytes against the BIN; this script does not repeat that comparison. These checks do not independently authenticate the PC mapping or validate all instruction encodings. An independent read-only review found no error in the immediate formulas or chosen mutation bits. It identified that unknown instruction kinds were accepted as branches; the script now rejects them with a separate negative control, which was added after that review.

Run separately:

```text
python -B experiments/v4160-105c4-selected-target-decode-next/probe.py
python -B -O experiments/v4160-105c4-selected-target-decode-next/probe.py
```

Both returned `SELECTED_ONLY` and seven immediate-bit negative controls passed.

`compare_elf.py` independently reads fixed-hash `original.elf` and `split.elf` from each of the two historical runs. It checks nine selected output sections' names, addresses, sizes and entire payloads against the pinned BIN: 108 bytes per ELF, including all seven decoded instruction ranges. Both `python -B` and `python -B -O` return `SELECTED_ONLY`, rejecting 28 instruction-byte and 36 section-byte in-memory changes. Corresponding original ELFs have identical hashes across runs, as do corresponding split ELFs: this is four file checks, not four independent artifacts. The small separate ELF reader is scoped to these pinned artifacts and is not a general validation of ELF or a proof of source provenance, linker behavior, relocation semantics, or unselected section equality. Its comparison joins the earlier decoder's BIN observations to these linked bytes; it does not rebuild either ELF.

An independent read-only review found the fixed-site comparison sound but identified that `compare` did not reject negative BIN offsets if reused with other sites. A subsequent independent review confirmed the added guard, the negative-offset control and the nine-section loop. Another read-only review confirmed the final-two-byte positive case, upper-overflow control and positive-size guard; it noted the guard had no dedicated negative test. Zero and negative size controls were then added and both modes passed again. Those two new controls have not yet received independent review. The reviewers did not execute the script.
