# Static review — incomplete; not an approval

The requested fresh-object experiment has **not** been implemented or run.

Review of `v4160-105c4-reloc-normalization-turn/observe.py` before reuse:

- `parse` requires the named target to be a defined global function in its own section. The fresh split object instead has an undefined named target; permitting `SHN_UNDEF` must be confined to that exact symbol, while retaining the defined-target validation for the original.
- `section_header_offset` assumes the target section index addresses a real target section. It cannot be used for the undefined target.
- Pair discovery currently matches LO relocations by section and anchor value, but the expected signature must independently include the actual anchor's binding and section, and exact cardinality must be checked.
- The parser traverses RELA sections but silently skips REL sections. It cannot substantiate a complete non-target relocation comparison unless all relevant relocation sections and types are explicitly covered; otherwise report that comparison as unavailable/partial.
- Existing mutation controls operate on historical bytes, not the fresh original/split objects, and do not cover all requested fields. They are not evidence for the requested experiment.
- The existing drivers deliberately leave global `passed` false. Their helpers must not be imported or dynamically executed; integrating reviewed source into a new driver must preserve the guard/build checks and failure semantics.

Remaining work: implement and validate the bounded exact two-pair comparison at the fresh capture point; in-memory repack controls for type, addend, anchor value, target symbol index and offset with exact rejection checks; byte snapshots; normal and optimized Python runs. No conclusion about fresh object equivalence is established here.
