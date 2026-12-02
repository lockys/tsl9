# 0x105c4 paired selected link (offline diagnostic)

`selected_link_probe.py --baseline <saved-baseline>` freshly rebuilds the
140-input baseline and 141-input split-owner-plus-leaf candidates, checks both
relocatable alias links, then generates temporary paired fixed-address selected
linker scripts. Only the target input rule is substituted: the baseline section
is replaced by `.leaf` at `0x105c4`. The stock verifier and sources are not
modified. The result is deliberately `passed: false` and exits 1.

For each C/C++ pair the 6,278 selected sections (73,672 bytes) matched in
section type, flags, address, size and contents. The concatenated selected bytes
SHA-256 was `bec33ad5e949bcde7f12711a73fdcca773a043e615089d5dabcffdd7a174d35a`.
A section-by-section comparison against the pinned BIN found **zero byte
differences across those 73,672 selected bytes**, for both C and C++ baseline
links; the candidate sections equal the corresponding baseline sections. This
uses `BIN offset = address - 0x8000`. Selected sections can contain opaque or
assembly-backed material, so these bytes are not all recovered C source and
this does not establish total reverse-engineering completion. At `0x105c4` the
12 bytes matched the pinned reference BIN: `034535007115133515008280`.
At `0x1094c` and `0x10be4`, the linked AUIPC/ADDI
pairs each decode to `0x105c4` and match the BIN under the `0x8000` file-base
assumption. The selected ELF files had no PT_LOAD and are deleted afterward.

Strict links without external addresses failed with exactly six selected-code
undefined symbols on both sides. The successful comparison assumes their
explicit listed addresses and GP `0x20004000`, not measured runtime values. The
unplaced aggregate has seven undefined names; only six occur in this selected
link. The linker SHA-256 was
`fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`,
recorded and checked stable across the operation but not independently trusted.

`test_selected_link_probe.py` runs actual paired links, flips a byte in the
real candidate leaf object and confirms the post-link comparison detects it,
tests pair decoding and malformed instructions, and checks that modifying a
copy of the actual BIN target bytes is reported as a difference (including boundary and
length guards). Four tests passed in normal Python and four under `-O`. This is a bounded selected-section
comparison, not proof of every section, ELF metadata, provider, ABI, reachable
runtime, complete firmware or flashability. Baseline objects and include/tool
closure remain trusted. Prior observed symbol and unlinked addrsig differences
remain unresolved. The paired pre-link aggregate now checks the two actual
HI20 target relocations and their LO12-I partners, including zero addends,
target section/value/size/binding and the local AUIPC-label section/value.
`test_prelink_caller_pairs.py` changes real C/C++ baseline ELF relocation types,
addends, LO12 reference and label value for both callers; all 24 mutations are
rejected in normal and optimized Python. Redirecting LO12 to the target is
rejected first by the target-relocation inventory, rather than the label guard.
Additional negative placement/alias controls remain work for a stricter proof.
