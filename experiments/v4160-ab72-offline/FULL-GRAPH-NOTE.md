# AB72 candidate in a placed diagnostic graph

`full_graph_probe.py` places the saved aggregate baseline and the split-owner
AB72 C candidate separately. It links all 85 independently compiled dispatcher
fragments directly into each graph, with no relaxation. The C and C++ runs each
compare 6,364 selected file-backed sections (76,800 bytes) against one another
and against the pinned original BIN, with zero differing bytes. Paired section
comparisons include type, flags, address, size, contents and alignment. The
probe also reports the allocated section names discarded by the selection and
checks that their inventory is unchanged; it does not place or semantically
verify those sections. AB72 occupies
`0xab72..0xab7b`; both its definition and the actual event-caller alias bind to
that section. The linked JAL at `0x13af0` decodes to `0xab72` and matches the
original bytes. Excluded/opaque and assembly-derived sections remain in this
comparison; this is not a claim that the whole BIN has been translated to C.

Before placement, the split aggregate and baseline also have equal normalized
multisets of 6,326 defined global/weak symbols per language, and 6,398 after
adding the 72 aliases. Rows retain symbol name, section identity, value, size,
full type/binding and other byte; target section names alone are normalized.
This excludes local symbols and cannot distinguish identical metadata entries.
Actual symbol-field mutations and synthetic duplicate and invalid-index controls
exercise this projection.

The 73 address-derived graph aliases are section-backed, but their intended
provider identities and ABI are assumed, not established. The four-byte default
provider at `0x1a69c` is copied from the same BIN being compared. Both graphs
need the numeric resident witness `0x40000`; the candidate additionally needs
a numeric `tsl9_ab72_data=0x2000bee7` witness. Removing those witnesses makes
strict linking report the expected undefined symbols. A wrong AB72 data
address and a mutation of the candidate's target instructions are each detected.
The fragment subexperiment independently checks missing fragments and an
incorrect internal alias.

Both resulting diagnostic ELFs have zero `PT_LOAD` segments. The original
aggregate is reconstructed from saved inputs, whose provenance and compiler
transitive dependencies are not completely fixed. Numeric witnesses, local
cross-object offsets, complete non-target symbol-table equivalence, provider
behavior, ABI, physical RAM and runtime operation are not validated. This is not a loadable or flashable image and does not
formally integrate the C candidate into the repository's build.

Run `python -B test_full_graph_probe.py` and again with `-O -B`; the script
itself deliberately returns `passed: false` and exits 1.
