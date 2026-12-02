# Temporary section-backed default-data link

`selected_link_defaults_probe.py --baseline <saved-baseline>` extends the paired
selected diagnostic with one temporary allocatable four-byte data section at
`0x1a69c`. Its symbol `tsl9_settings_default_data_1a69c` is defined by that
section rather than with an absolute `--defsym` witness. The bytes are extracted
from the same pinned reference BIN, compiled as a temporary `.incbin` object,
and are neither dumped nor committed. This is **not independent recovery of
the data or evidence of its semantics**. Temporary objects and images are
removed when the experiment finishes.

Under both recorded C and C++ profiles, 6,279 selected sections totaling
73,676 bytes match between the baseline and the `0x105c4` candidate and match
the reference bytes under the `0x8000` BIN base assumption. The placed default
symbol is section-backed, has size four and value `0x1a69c`. The output ELF
has no `PT_LOAD`. The link still assumes five numeric external addresses, the
GP value and the baseline/compiler environment; it excludes the 3,124-byte
dispatcher and cannot establish ABI, memory ownership, execution, whole-image
or flashability equivalence. Existing unlinked addrsig/symbol differences
remain unresolved.

For both baseline and candidate the script performs a negative link without the
data object and checks that the sole undefined symbol is the default-data
symbol. The caller at `0x131aa` has an actual HI20/LO12 relocation pair to
the undefined symbol before linking; the resulting pair resolves to the
section-backed `0x1a69c` and matches the original BIN in both links. The pair
alone establishes an address, not the behavior or memory extent of the
indirect provider. `test_default_caller_pair.py` mutates six relocation or
label fields in each original C/C++ aggregate and checks rejection.
`test_selected_link_defaults_probe.py` exercises both profiles and confirms an
intentionally altered provider byte is rejected after linking. The three tests
passed with normal Python and under `-O`. The overall diagnostic remains
`passed: false` and exits 1 by design.
