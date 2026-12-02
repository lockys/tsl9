# Fresh 0x105c4 ET_REL survey (incomplete)

`compare_actual.py` is an observation tool, not a gate: it intentionally sets
`passed: false` and exits 1. It removes the byte-pinned original definition in
memory (the existing surrounding declaration remains), and compiles original,
split and independent C leaf using the recorded manifest profile for C and
C++. The independent leaf uses a macro rename and `-nostdinc`. It checks each
of the three target symbols and the original 12-byte BIN window using the
pinned helper. It does not change the source tree or execute target code.

A fresh local run reports, for both languages, identical selected non-target
section projections and identical ordered relocation projections after replacing
the target symbol's detailed identity with its name; two input relocations
reference the target. Resolving input `.llvm_addrsig` through each input's linked
symbol table gives the original list with the target removed in the split and
only the target in the leaf. An additional projection includes resolved symbol
section, value, size, binding, type and other fields for non-target entries;
the projected original-without-target and split sequences agree in both
languages. The target's definition transition is checked separately. These
are input observations, not proof that a future combined object's addrsig
preserves identity.

The non-target symbol multiset, compared by name, resolved section name, value,
size, binding, type and visibility/other, differs as compiled: removing the
leaf shifts local `$x.NUM` and `$d.NUM` mapping-symbol ordinals. For this
specific observation, replacing just the numeric suffix of local, NOTYPE
mapping symbols with an ordinal placeholder makes the compared multisets
identical for both languages. Raw inequality remains visible in the report;
the normalization is a diagnostic assumption, not proof of linker equivalence.
The target section is separately inventoried for unexpected symbols other than
the target and local mapping symbols; none were observed in either language.

A separate narrow header check inventories the 115 selected non-target sections
in each original and split object. The observed (type, flags) pairs are
(1, 6) for 112 sections and one each of (1, 48), (1, 0), and
(0x70000003, 0). Every selected section has zero `sh_link` and `sh_info`.
The check rejects other type/flag pairs or nonzero fields instead of attempting
to interpret them. Section indices differ between original and split; names
are used for this selected comparison. This is not a general ELF rule.

`test_compare_actual.py` recompiles all six actual inputs and captures the
object bytes before their temporary directory disappears. It compares these
observations and mutates an actual non-target section byte, one actual RELA
addend byte, the addrsig's section-header link, and the target's symbol size,
for both C and C++. It additionally changes an actual non-target global
symbol's size and detects that in the normalized symbol projection, and moves a
non-target global symbol into the target section to test the separate inventory. The section
and relocation projections detect the first two changes; the addrsig resolver
and existing target checker reject the other two. Both ordinary and `-O`
Python modes pass seven tests. An actual selected section's `sh_link`,
`sh_info`, and flags mutations are rejected, while sections with shifted
indices compare equal. A synthetic addrsig case shows why names alone
are insufficient when same-named symbols have different sections; entries
with identical projected metadata remain indistinguishable. These controls do not cover every section,
relocation, symbol, or corruption, and are not a general ELF validator.

The input owner, leaf, BIN, build manifest, compiler, linker and parser script
have local SHA-256 pins, but the owner compile does not pin its full include
closure or isolate its environment; snapshot checks are not protection against
concurrent edits. The section comparison excludes metadata tables, relocations,
addrsig and the target section and does not compare all section header fields.
The relocation projection normalizes target symbol details; those details are
checked separately, not inferred from the projection. Symbol table ordering,
raw mapping ordinals under the normalized comparison, and complete section
metadata are not compared. `sh_link` and `sh_info` are only checked for zero
in the selected narrow-profile sections; relocation and excluded-section
headers are not covered by that check.

`test_relocation_header_profile.py` separately inspects 86 RELA headers in
each freshly compiled original/split object, resolving targets by unique
section name rather than section index. The same inventory is now included in
`compare_actual.py`'s report; it is a narrow observed-profile check, not a
general ELF validator.
Changing real `sh_flags` leaves the older entry-only relocation comparison
unchanged but is rejected by this check. Real valid-index target redirection
and invalid `sh_link` are also rejected; duplicate target names are tested on
an in-memory synthetic parsed object. Normal and optimized Python each pass
three tests. The parser and compiler remain trusted locally. Addrsig identity comparison cannot distinguish distinct symbols
whose projected metadata is identical. Relocation symbol names do not receive mapping-ordinal
normalization; a renumbered mapping symbol used in a relocation can produce a
false difference. None of these comparisons alone is an acceptance criterion. The independent leaf changes C
signature relative to the original declaration; matching object bytes cannot
establish runtime ABI. No final aggregate, full image, device execution, or
formal integration has been verified. Temporary paths in JSON command receipts
are ephemeral, and hashes are reproducibility aids rather than provenance.

Commands from the repo root:

```
python -B experiments/v4160-105c4-real-object-contract-next/compare_actual.py
python -B experiments/v4160-105c4-real-object-contract-next/test_compare_actual.py
python -O -B experiments/v4160-105c4-real-object-contract-next/test_compare_actual.py
```
