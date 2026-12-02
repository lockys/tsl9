# AB72 owner split: restricted offline diagnostic

`owner_split_diagnostic.py` compiles temporary copies of the real
`src/native/receive/state_leaf_reads.c` owner, with and without its exact AB72
definition, using the manifest's `queue-consumer-a0-a5` C11/C++17 flags. For
both languages, 48 selected non-target section fields and bytes agree after
the removal; the newly compiled original also agrees with the saved baseline
owner on that section projection, but not on all object bytes. Relocations,
symbol tables and all metadata are not covered by this projection.

The separate C candidate defines the original owner symbol. With the manifest
flags plus `-fpic -nostdinc`, a diagnostic link places it at 0xab72 and sets
`tsl9_ab72_data=0x2000bee7`; its ten bytes are `17150020034555378280`, matching
the original owner section. With manifest flags plus only `-nostdinc`, the
candidate links as `37c50020034575ee8280`, **not** the original encoding. The
exact manifest-only setting therefore cannot be called byte-equivalent.

Run `python -B test_owner_split_diagnostic.py` and repeat with `-O -B`; negative
checks cover an input hash mismatch and missing saved owner. The tool also pins
the owner, leaf, manifest, BIN, parser and executables and rereads them, but
compiler dependencies and baseline provenance are not fully secured. No real
aggregate insertion, alias verification, placement across the full graph,
runtime ABI, physical RAM mapping, device test or flashable image is proved.
The script reports `passed: false` and exits 1 intentionally.
