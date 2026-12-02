# AB72 candidate in an unplaced aggregate

`aggregate_split_probe.py` rebuilds the saved 140-input baseline byte for byte,
then replaces the `state-leaf-reads` input with a freshly compiled split owner
and the pure-C AB72 candidate (141 inputs), separately for C and C++. It uses
manifest profile flags for both and adds `-fpic -nostdinc` for the candidate.
After the 72 compact-map aliases are applied, the saved baseline relink also
matches byte for byte and all 72 alias bindings are verified, including the
real event-caller alias to the candidate definition.

Excluding the target section, the candidate's allocated-section projection
matches the baseline: 6,324 sections in C and 6,325 in C++. A projection of
non-target relocation rows also matches. These projections are not a complete
ELF/symbol-table equivalence proof. The candidate adds one undefined symbol,
`tsl9_ab72_data`, and two target relocations: PC-relative HI20 to that symbol
at offset 0 and LO12-I to the local HI anchor at offset 4. Its **unplaced**
bytes are `17050000034505008280`, not the resolved original bytes; this is
expected while the address remains undefined, not proof of a successful final
placement. The separate owner-split diagnostic exercises one numeric-address
placement; it does not place the aggregate.

Checks detect an omitted target definition, a duplicate candidate, a wrong
AB72 alias, a missing saved input and an actual non-target object byte mutation.
Run `python -B test_aggregate_split_probe.py`, then repeat with `-O -B`.

The saved object set and compiler dependency closure are trusted; hash pins and
before/after checks do not establish their complete provenance. This is an
unplaced, offline ET_REL experiment, not the final placed graph, runtime ABI,
physical RAM, device behavior or flashable firmware. The standalone script
intentionally reports `passed: false` and exits 1.
