# AB72 + B3DA shared-owner split: isolated diagnostic

`dual_owner_probe.py` removes both original definitions from one temporary copy
of `src/native/receive/state_leaf_reads.c` and compiles that split owner with
both pure C candidates, in C11 and C++17. It does not modify the original
owner, the firmware BIN, or the stock build.

For each language it checks 47 non-target section projections, unique global
function symbols at offset zero in the intended sections, and each leaf's two
relocations and LO12 anchor. The two leaves are then placed together at their
original addresses with numeric data witnesses. Both 10-byte outputs are
compared with independently extracted slices of the SHA-pinned original BIN.
The controls omit or duplicate either leaf, try an unsplit original owner with
each leaf, use wrong numeric data witnesses, and reject missing or duplicate
source anchors and an incorrect input pin. These controls are not a complete
ABI or relocation mutation suite.

The leaves use the manifest profile **plus `-fpic -nostdinc`**. The three-object
ET_REL and the two-leaf placed link are not the complete 140-object aggregate
or the 76,800-byte selected graph. The numerical addresses are assumptions;
there is no claim of resident-provider behavior, physical RAM ownership,
flashability, device execution, or complete toolchain dependency provenance.
The script deliberately reports `passed: false` even on success, with
`isolated_checks_passed: true`.

Run on the existing Windows toolchain:

```text
python -B experiments/v4160-two-leaf-offline/test_dual_owner_probe.py
python -OB experiments/v4160-two-leaf-offline/test_dual_owner_probe.py
```

`dual_aggregate_probe.py` additionally rebuilds the saved 140-input baseline
and replaces the shared owner with split owner plus two leaves (142 inputs).
In C and C++, it compares non-target allocated-section, relocation and
global/weak symbol projections, checks the two unplaced leaf instruction and
relocation profiles, and verifies 72 aliases. Actual object mutations exercise
both leaf code and relocation checks as well as a non-target section. The
saved inputs are not a fresh compilation, locals and all ELF metadata are not
covered, and the candidate's RAM relocations remain unresolved.

```text
python -B experiments/v4160-two-leaf-offline/test_dual_aggregate_probe.py
python -OB experiments/v4160-two-leaf-offline/test_dual_aggregate_probe.py
```

`dual_full_graph_probe.py` places both candidates alongside all 85 dispatcher
fragments and a four-byte default copied from the pinned reference BIN. For
both C and C++, the baseline and candidate each contain 6,364 selected
sections totaling 76,800 bytes, equal to the reference BIN; both original JAL
callers and 72 placed aliases are checked. Separately changing either leaf's
numeric RAM witness or machine code is detected. Additional controls mutate
a placed alias, duplicate an alias name, and alter a non-target caller section.
The two RAM addresses and section-backed aliases remain assumptions, the
four-byte default is not independently recovered, and the selected graph has
no PT_LOAD: it is neither a flashable image nor runtime or ABI proof. The
baseline uses saved objects, not a fresh compile; unselected allocated
sections are inventoried but not semantically validated.

```text
python -B experiments/v4160-two-leaf-offline/test_dual_full_graph_probe.py
python -OB experiments/v4160-two-leaf-offline/test_dual_full_graph_probe.py
```

`fresh_dual_graph_probe.py` first invokes the stock aggregate builder in a
new temporary directory, checks the stock inventory and four aggregate hashes,
then uses its 140 newly built input objects for the same joint graph. The
original module baseline is restored even on graph failure. This is still a
stock build followed by a diagnostic candidate graph, not stock integration.
The source hash checks occur after module import and do not establish executed
bytecode identity; transitive tools, inputs and concurrent in-process baseline
overrides are not fully controlled. On completed isolated checks its CLI exits
zero while the JSON `passed` field stays false; errors exit nonzero.

```text
python -B experiments/v4160-two-leaf-offline/test_fresh_dual_graph_probe.py
python -OB experiments/v4160-two-leaf-offline/test_fresh_dual_graph_probe.py
```

`triple_aggregate_probe.py` combines the 105c4 split from its separate owner
with both leaves above: the 140 saved inputs become 143. For C and C++, it
checks non-target section, relocation and global/weak projections, all three
targets, both 105c4 caller HI20/LO12 pairs and 72 aliases. Missing and
duplicate leaves, both wrong aliases, a wrong 105c4 predicate, and mutations
of real target code and caller relocations are detected. The aggregate remains
unplaced; AB72/B3DA data symbols are unresolved. Aggregate addrsig identity,
local symbols, full metadata and ABI are not proved; saved input provenance
and compiler dependency closure are not fully pinned.

```text
python -B experiments/v4160-two-leaf-offline/test_triple_aggregate_probe.py
python -OB experiments/v4160-two-leaf-offline/test_triple_aggregate_probe.py
```

`triple_full_graph_probe.py` places all three candidates together with the
85 dispatcher fragments in the diagnostic graph. Both C and C++ compare 6364
sections covering all 76800 bytes to the pinned BIN; the two 105c4 AUIPC/ADDI
references and both getter JALs are checked. Real target, alias, selected
non-target and RAM witness controls are included. This remains a zero-PT_LOAD
link with BIN-derived default data and numerical address assumptions, not an
independently recovered firmware image, ABI proof or device test. A separately compiled wrong 105c4 predicate is also linked into the same
placed graph; the same section and BIN comparisons detect one changed byte
in the 105c4 section in both C and C++.

```text
python -B experiments/v4160-two-leaf-offline/test_triple_full_graph_probe.py
python -OB experiments/v4160-two-leaf-offline/test_triple_full_graph_probe.py
```

`fresh_triple_graph_probe.py` rebuilds the 140-object stock inputs for each
language, checks four aggregate hashes against the saved baseline, then runs
the triple graph against those fresh inputs. Its tests cover both build and
report rejection when the third target, callers or mutation result changes.
The stock build itself still does not integrate the three candidates; the
provenance, numerical-address and no-PT_LOAD limitations above remain.

```text
python -B experiments/v4160-two-leaf-offline/test_fresh_triple_graph_probe.py
python -OB experiments/v4160-two-leaf-offline/test_fresh_triple_graph_probe.py
```

The existing checks do not establish the hardware provider behavior, complete
ABI equivalence, or formal integration of these candidates into the source.
