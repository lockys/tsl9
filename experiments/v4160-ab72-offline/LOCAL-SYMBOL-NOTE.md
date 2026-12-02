# AB72 local symbol projection

`local_symbol_probe.py` compares baseline and split-candidate alias-aggregate
local symbols as multisets. In both language profiles, there are no baseline-only
rows and exactly three candidate-only rows: one `$d` in `.comment`, one `$d`
at ABS, and one `.Lpcrel_hi0` at offset 0 in the renamed target section. C has
13,156 baseline rows and C++ has 13,178. The script fails if this exact delta
changes; tests also mutate real local-symbol fields and check duplicate and
unsupported-index controls.

The projection omits local STT_FILE and normalizes the numeric ordinals in
local `$x.N` and `$d.N` mapping labels, so it is not raw symbol-table identity.
It compares resolved section names, values, sizes, info and other bytes and
preserves multiplicities, but equal metadata does not prove individual symbol
identity. The target-local PC-relative label is an observed extra symbol, not
proof of its relocation semantics; see the target placement and original-byte
comparison in `FULL-GRAPH-NOTE.md`. The baseline compiler dependency closure
and runtime behavior remain unverified.
