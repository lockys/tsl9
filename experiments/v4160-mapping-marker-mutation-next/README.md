# Synthetic attribute mapping-marker mutation

Offline, isolated follow-up to `../v4160-mapping-markers-origin-next`. This uses freshly compiled **synthetic** RISC-V ELF32 ET_REL objects, not firmware. No metadata gate or device is touched.

## Reproduce

From the repository root, on the indexed Windows NDK toolchain:

```
python -B experiments/v4160-mapping-marker-mutation-next/probe.py
python -B experiments/v4160-mapping-marker-mutation-next/test_probe.py
python -B -O experiments/v4160-mapping-marker-mutation-next/test_probe.py
```

The script uses the prior experiment's pinned Clang, LLD, flags and SHA-256-pinned ELF decoder. Tools are hash checked before and after. `receipt.json` records one fresh run, including commands, exit status, tool hashes, decoded inputs and outputs; temporary paths in it are no longer live. Runs make and remove a private temporary directory here.

## Intervention and controls

The `tiny` C object is copied. The unique marker owned by the unique `.riscv.attributes` section must be a local zero-valued, zero-sized, unreferenced `$d.` followed by decimal digits. Any additional `$d`, `$x`, `$d.*` or `$x.*` marker on that section invalidates uniqueness. The linked symbol string table is checked for other symbol or section-name references overlapping the byte, then only its leading `$` is replaced with `z`. The synthetic run changed `$d.2` to `zd.2` at file offset 446, symbol index 4. No string table is resized and no symbol table field is edited.

Both versions are reparsed; the full file is required to differ only at that byte, section headers, section contents other than that one string byte, all relocation records, all symbol entries and every other decoded symbol name must match. Checks use explicit exceptions, including under `-O`. Tests exercise missing marker, shared string reference, unexpected extra byte, and output-check negative controls.

Real `ld.lld -r --no-relax` links compare original and mutated alone, after `base`, before `base`, and with `mixed` (a genuine instruction/data transition). An unchanged object copy is linked as a baseline control; its complete decoded section, symbol and relocation inventories, ELF and section headers, and section bytes are compared, omitting only the path and file hash. The standalone probe and tests use the same validator before a result is returned. All commands succeeded. In the recorded run the mutation removes exactly one `$d.2` ABS mapping marker from each output's mapping multiset; `zd.2` is absent from each baseline and appears instead as exactly one otherwise zero-field ABS symbol, with no other ABS multiset changes. Other mapping markers, including `.text.mixed` `$d.1` at value 2, remain in the compared multiset. The input attribute section and its bytes were not removed or changed.

## Interpretation limits

This controlled one-byte intervention supports a causal link between this specific input symbol name and the corresponding output ABS marker for this synthetic case and pinned linker. It does not establish internal linker implementation or unique lineage among indistinguishable duplicate markers, and does not show that attributes section contents alone create markers. It does not prove behavior for other versions, arbitrary objects, real firmware, final executable links, or device behavior. The earlier attribute-free compiler control remained unsupported; this experiment does not resolve that limitation.
