# Real TX callers: bounded partial result

**Not achieved: no proof of caller-to-compiled-TX binding.** This experiment records a reproducible intermediate result only. It does not extract caller sections, remove the 13 TX sections, compile `tx.c`, or perform any link. In particular, the private mutated aggregate still contains all 13 TX sections and their other definitions; it must not be used as evidence of replacement. There is no decoded linked target or section-backed final symbol evidence. Missing TX, missing RAM, and wrong-TX linker controls have not been tested.

Run from the repository root, offline:

```text
python -B experiments/v4160-tx-real-callers-next/verify.py
python -OB experiments/v4160-tx-real-callers-next/verify.py
```

Both runs completed; `result-normal.json` and `result-optimized.json` contain their output. `passed: false` and `PARTIAL_NOT_LINK_PROOF` are deliberate. The zero process exit indicates only that these bounded checks succeeded, not that the requested proof succeeded.

For each of the four SHA-256-pinned saved aggregates (including C and C++), the existing pinned survey identifies the 13 TX sections and eight incoming relocations. The new verifier explicitly checks the expected owner, offset, type, addend and symbol tuples, then copies the aggregate into a temporary directory inside this experiment. In that private copy it changes only the target symbol's `st_value` and `st_shndx` to zero; all other bytes are checked unchanged. It reparses the copy and checks those same tuples and all eight full caller section byte strings against the original. This is an in-place undefined-symbol experiment, **not** extraction or removal of the old TX implementation.

As a narrowly attributed negative, it mutates the addend of the first actual incoming relocation in a private copy and confirms that the tuple comparison rejects it. This does not test linker behavior or establish rejection of other kinds of mutation. Input hashes are recorded before and after for the aggregate files, survey, parser, compact layout and candidate `tx.c`; the survey separately checks its parser and layout pins. This is local identity evidence, not authenticity or protection against transient concurrent modifications. The verifier reuses the existing survey and ELF parser, so its inventory is not an independent parser validation. It makes no runtime, firmware-integration, physical-memory, or flashability claim.

To finish the requested proof, preserve the eight actual caller sections and their complete dependencies in an ET_REL without the original TX definitions, validate all relocation tuples and section bytes through that transformation, and construct a strict fixed-address link with separately compiled candidate TX and conditional RAM. Compare every caller byte to an appropriate fixed-address baseline, decode each relocation's target as `0x8a56`, check section ownership, and implement independently attributed missing/wrong/mutated input controls. None of those claims follows from the current result.
