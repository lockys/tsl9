# Bounded non-10408 relocation comparison

Offline, local-observed comparison, **not approval or external certification**. `policy.json` was fixed from `v4160-eight-leaf-symbol-delta/inventory.json`: counts and SHA-256 of the prior artifact's compact sorted-key relocation *delta*, not a pre-existing digest of the new stronger projection. The artifact hash is pinned, but `policy.json` itself is not pinned. These local observations are not a prior certification of the new projection. The previous audit is code-pinned and actually loaded; its inherited loader checks all eight existing seven/eight object pins. No rebuild is performed.

For each pair this compares all RELA records except owner `.text.tsl9_state_leaf_entry_10408`. Projection: owner name/type/flags/alignment; offset/type/addend; locally resolved full target key (including name, definition section, value, size, info and other). The existing `keys` implementation rejects duplicate site keys `(owner, offset, type, addend)`, not every collision at the same offset, and rejects ambiguous referenced targets. PCREL LO anchors resolve uniquely to HI only among the selected non-10408 records in the same owner, not across the whole ELF; the projection retains both label and HI target. Same-name targets with different definition identities are distinct; identical full keys for a referenced target are rejected. Raw relocation section, relocation ordinal, symbol table index and target index are recorded per object in the JSON output, but are not cross-object identity. Every relocation's symbol index and linked table is checked locally. Undefined named and null symbols are supported; reserved symbol indices are rejected for selected targets. The only supported relocation types are those listed in the script, including RISC-V type 57 observed in C++. REL, RELR, DYNSYM, extended symbol indices and multiple symtabs fail closed. Duplicate *unreferenced* symbols are not rejected. This is not a general ELF validator; it uses the prior snapshot parser and is bounded to these inputs and listed forms.

Observed stronger projection digests (new measurements, not prior-artifact assertions):

| pair | count each | projection SHA-256 |
|---|---:|---|
| candidate-aliases-c | 5310 | 2b280a7ceec4e164e6c7cc0a3aa824de30a6fe0a705430c5e09500e973d51a66 |
| candidate-aliases-cpp | 5333 | 86a9ecdb1f91bd0bbb301a2711be2a84535941e33729e2e0aa377acd224b8a56 |
| unplaced-c | 5310 | 6e72e2e32eb77f9a3cd9be31a7489e0c26dae82821719d525fd1b8988b15bd1b |
| unplaced-cpp | 5333 | c1ea0efa240e158565a4e4fedf813d75a441d2de6c08d24fa5aaf3c61d985328 |

The selected projection is equal in each pair; this says nothing about excluded 10408, section bytes, full symbol inventories, executable behavior, source provenance, link output or flashability. `overall` remains false and the audit always exits 1 even when the bounded check passes. Errors also fail closed. Output can be large because it records each raw index.

```
python -B experiments/v4160-eight-leaf-nonleaf-reloc-bounded/audit.py
python -O -B experiments/v4160-eight-leaf-nonleaf-reloc-bounded/audit.py
python -B experiments/v4160-eight-leaf-nonleaf-reloc-bounded/test_audit.py
python -O -B experiments/v4160-eight-leaf-nonleaf-reloc-bounded/test_audit.py
```

Tests call `main` with controlled in-memory policy and prior artifact, recomputing the local artifact pin and isolating the loader, to check exact rejection of a wrong count, wrong prior delta digest and boolean/integer count collision. Counts must be two nonnegative actual integers, not booleans. These inputs and pins are local test policy, not external authentication; the separate loader pin test exercises object identity.

Other tests mutate in-memory copies of actual ELF objects. One appends a same-name, same-value symbol with a different valid definition section and redirects a relocation; it checks the resulting projection mismatch (the separate duplicate-target test checks the exact semantic-collision rejection). Separate local and global same-binding permutations preserve the symtab `sh_info` boundary, remap references, reorder relocation entries, and check every RELAX retains index zero. The local case explicitly follows a PCREL LO label to its HI and checks the original HI target in the resulting projection. Expected projection values are derived from the original projection and parser, **not an independent oracle**. These are finite examples, not coverage of every permutation, field, collision or ELF form. No firmware or hardware execution.
