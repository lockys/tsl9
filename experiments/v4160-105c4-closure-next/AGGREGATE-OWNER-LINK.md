# Aggregate-owned counter window in the 105c4 selected link

This offline diagnostic links the existing `0x1ab48` eight-byte source-defined owner from each original and split/leaf aggregate. Unlike the preceding replacement-provider experiment, it does not insert a second provider or use `--allow-multiple-definition`. The linker still creates the consumer alias artificially with `--defsym=alias=owner`; the other five witness addresses and GP remain assumptions.

For C and C++, the original owner section, symbol attributes and bytes are checked before linking. Both selected links check the section-backed owner and alias, the decoded caller at `0xa14e`, baseline/candidate section equality, and selected bytes against the original BIN. The closure-captured object bytes are copied into temporary files, not proven to be the same file entities; the other baseline inputs and tool provenance are not independently established here.

Set `TSL9_AGGREGATE_BASELINE` to a compatible stock aggregate and run `python -B experiments/v4160-105c4-closure-next/test_aggregate_owner_link.py` (also with `-O`). The real positive is followed by offset, missing alias and duplicate-object linker controls for the baseline link in each language; owner-byte mutations are rejected for both baseline and candidate. On the local baseline both normal and `-O` runs passed one test including all controls.

This is not a full-image, runtime, ABI or hardware verification: selected sections only, assumed address mapping, artificial aliases and witnesses, and no `PT_LOAD`. The eight-byte window does not prove the counter's global range. It is not a flashable image or formal source integration.
