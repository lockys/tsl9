# 0x105c4 selected-layout inventory (planning only)

`selected_layout_inventory.py` applies the existing pinned compact-map selection
rules to the saved C and C++ baseline alias aggregates. For the current saved
inputs, each selects 6,278 allocated sections totaling 73,672 bytes; 46 C and
47 C++ allocated section entries are not selected. The target is uniquely
selected at `0x105c4` with size 12. The proposed candidate rule substitutes
input `.leaf` for the baseline target section while preserving that address and
output identity. No candidate ELF is linked or checked by this planning step.
The selected ranges and their complement partition the 76,800-byte reference:
exactly two ranges are not selected, `0x14056..0x14c89` (3,124 bytes) and
`0x1a69c..0x1a69f` (4 bytes). This establishes only layout coverage, not that
unselected bytes are unavailable or that selected bytes are recovered C. The
planning report records range hashes rather than dumping those bytes. These
are excluded from this selected link, not necessarily absent from the project:
`analysis/v4160-exclusion-inventory.md` documents 85 compiled instruction-level
fragments for the larger dispatcher range and a separate carrier for the four
bytes of defaults. The former share control-flow/frame context, and the latter
is currently an address witness, not a section-backed provider. Existing work
on these ranges must not be counted as zero, but neither representation alone
proves portable recovered C, linked provider behavior, or runtime equivalence.
See `analysis/v4160-ota-direct-link-blockers.zh-TW.md` for direct-link limits.
A later bounded selected-link experiment is described in `SELECTED-LINK.md`.

A prior different aggregate's placement experiment used 6,266 sections for
73,672 bytes. Equal total sizes do not establish identical section inventories,
addresses, bytes or provenance. The difference in section counts is not yet
explained here.

The inventory rejects overlaps, duplicate selected names, excluded-range entries,
a missing or resized target, and a `.leaf` collision in the baseline. Synthetic
controls and the saved inputs are exercised by `test_selected_layout_inventory.py`
under both normal and optimized Python. Partition tests cover empty/full gaps,
endpoints, overlapping selections, out-of-bounds ranges, zero size and wrong
reference length. It is deliberately fail-closed and
reports `passed: false`: baseline object provenance is trusted, unselected
allocated sections are not checked, and no candidate, relocation, ABI, runtime,
whole image or hardware equivalence is established. The final placement must
also check candidate section uniqueness, generated linker rules, all linked
outputs, relocation targets, missing symbols and negative controls.
