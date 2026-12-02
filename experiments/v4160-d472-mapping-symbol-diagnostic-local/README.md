# D472 raw mapping-symbol diagnostic

This is a separate offline observation, not a replacement for the existing
fail-closed inspection. It recreates split and renamed candidate inputs using the
existing pinned probes, source, formal C/C++ flags, Clang and LLD. It compiles
both objects and links with `-r --no-relax`; temporary files are contained here
and removed. Input and tool hashes are checked before and after the run, not continuously; a transient change restored between checks can escape detection. The post-run mutation test simulates changed reads, not an on-disk mutation. The
existing experiment and its checks are unchanged. No target code is executed,
emulated, flashed, or installed.

Run from the repository root:

```
python -B experiments/v4160-d472-mapping-symbol-diagnostic-local/diagnostic.py
python -B experiments/v4160-d472-mapping-symbol-diagnostic-local/test_diagnostic.py
python -B -O experiments/v4160-d472-mapping-symbol-diagnostic-local/test_diagnostic.py
```

The checked-in `result.json` is a historical receipt; do not overwrite it.
The diagnostic prints fresh output to stdout, so save any new receipt under a
separate, unused filename. For each numbered-prefix `$x.` / `$d.`
symbol it preserves the exact name and index, raw ELF fields, owner and section
size, every safety predicate separately, and all referencing relocations. Invalid
or special ownership makes section-range checking fail rather than indexing a
special section. The diagnostic makes no normalization and never treats an
unsafe symbol as safe. The independent bounded struct-based ELF32 decoder and
existing reader compare complete ordered inventories of section index/name/size,
symbol fields, and relocation fields before filtering; multiplicity is retained.
Selection and predicate evaluation still use the same `report()` implementation
for both decoders, so their agreement does not independently validate either.
The decoder is restricted to the pinned compiler output: it is not a fail-closed
general ELF validator, does not check all section bounds or relocation offsets
against target sizes, and does not validate the entire ELF, addrsig, or retained
projection. Malformed objects outside its bounded checks must not be trusted.

Fresh output includes hashes of generated and original sources and exact ordered
command argument vectors and working directories; temporary paths cease to exist
after the run. The checked-in `result.json` is the historical run, predating
these provenance and complete-inventory fields. Tests compare fresh mapping rows
against that historical baseline, including the 46/3/49 counts and input safety;
the historical receipt cannot substantiate the new fields. These hashes do not establish tool trust or capture all tool dependencies.

In the historical recorded run both languages have 46 split, 3 candidate and 49
linked numbered-prefix mapping symbols. All split and candidate rows pass these
predicates. Both linked objects have two failures: symbol 47 `$d.45` and symbol
97 `$d.2`, each with section index 65521 (`ABS`), value, size, info and other
all zero and no relocation references. Their name and metadata predicates pass;
owner and section-range predicates fail. All other linked rows pass. Both
independent decoder comparisons agree for every object. These observations
explain why the existing generic unsafe-mapping error can occur, but do not
resolve the historical retained symbol differences or establish retention,
caller binding, ABI, firmware, runtime, or full-image equivalence. The linked
objects and their symbols remain unmodified.
