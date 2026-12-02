# Fresh dispatcher ET_REL section mapping

Offline diagnostic only. `map_sections.py` calls the existing `dispatcher_full_direct.py` observer while each newly compiled object still exists. It records all relocations from each of 85 C and 85 C++ objects, the object SHA-256, original owner address/size and actual section index/name, relocation section and source section, raw offset/type/addend, symbol-table index, symbol info/value and raw `st_shndx`. The resolved index/name is unknown for undefined, reserved, extended or out-of-range indices; no index 3 assumption is made. Raw ELF relocation and symbol entries are cross-checked against the existing parser per file; every relocation offset must lie in its actual source section. Supported instruction widths are separately bounded in the owner section.

For RISC-V types 16, 17, 44 and 45 only, local `S` is projected from the original owner address plus a bounded local value **only when the actual symbol section is that owner**. Undefined global symbols may instead use the direct experiment's independently linked numeric witnesses; their `st_shndx` remains unknown. `S+A`, `P`, alignment, 32-bit bounds and encoding displacement ranges are checked before classifying `[0x8a56,0x8b6e)` as TX. Other cases remain unknown. This is a conditional original-coordinate projection, **not provider binding**, an integrated link, instruction decoding, ABI or runtime evidence. The underlying experiment compares its independently linked fragments with the reference and tests controls; compiler dependency closure is not pinned. Neither these counts nor zero unknown establishes complete control-flow coverage.

## Reproduce

Run from the repository root using the locally configured toolchain required by the existing direct experiment:

```
python -B experiments/v4160-dispatch-section-map-next/test_map_sections.py
python -B -O experiments/v4160-dispatch-section-map-next/test_map_sections.py
python -B experiments/v4160-dispatch-section-map-next/map_sections.py
```

The run prints a uniquely named system-temporary report path and counts; it accepts and saves no input JSON. Build objects are temporary. The report is diagnostic and can contain local environment details; do not copy it into this directory. The five tests exercise arithmetic boundaries, same-section identity, unknown/error paths and synthetic raw-file checking; they are not independent relocation oracles.

A fresh local run observed per profile: 299 relocations (types 16: 104, 17: 141, 44: 15, 45: 39), 214 local same-owner and 85 numeric-witness projections; 1 inside TX, 298 outside, 0 unknown. The inside witness is `tsl9_dispatch23_filter_8a56` at owner `0x1471a`, offset `0x1e`, projected target `0x8a56`. These are observations, not guaranteed counts or proof of a bound provider.
