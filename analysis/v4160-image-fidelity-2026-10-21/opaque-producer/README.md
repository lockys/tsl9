# Opaque source-image storage component

This component preserves the95 source bytes not represented by the current681-allocation native stage. It defines ten private `const uint8_t` arrays solely for source-image fidelity. Metadata kind is **opaque-image**: neither a decodable sequence, loop nor zero run is thereby identified as original code, data, padding, an inert region or a runtime provider.

The checker independently parses both current actual objects and numeric witnesses from receipt `retained-data-extension-3d426088c0054523ac9c7de854e10e8a/verification.json`, SHA256 `cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805`. It verifies681 allocation roles,8280 relocations, the one actual resident UND and every inherited non-RAM witness byte against the pinned original ID2966 BIN. Existing physical storage is nonoverlapping and covers76705 original bytes. Subtracting that checked coverage from the76800-byte source yields:

| Original interval | Bytes |
|---|---:|
| `8004..8038` |52|
| `81CA..81DE` |20|
| `8446..8448` |2|
| `8496..8498` |2|
| `851E..8520` |2|
| `18630..18638` |8|
| `19CA6..19CA8` |2|
| `19D66..19D68` |2|
| `19DD2..19DD4` |2|
| `19DF9..19DFC` |3|

Each new section is PROGBITS, flags2 (allocated/read-only), alignment1, with one GLOBAL OBJECT of the actual finite byte size at offset0. Names use `.rodata.tsl9v4160.image_only_<VA>` and `__tsl9v4160_image_only_<VA>`. The C++ header preserves C linkage. No canonical address label, ABS alias, code provider, pointer relocation or additional semantic type is supplied. Existing source/domain/callback and resident obligations remain unchanged; the original roles and complete logical extents of these spans are unproved.

The standalone LLVM18 RV32 compile audit verifies actual C11/C++17 ET_REL objects: ten allocations,95 bytes, ten private OBJECT definitions, zero executable bytes/sections,0 UND and0 RELA. The two object files are byte-identical. Fourteen actual ELF mutants per language are rejected through the same inspector, including ABS/type/size/value/binding/visibility changes, writable or executable flags, changed source bytes, extra global/UND and an actual added R32 record. These are compiled objects and parsed fixtures, never target executions.

`plan.json` pins the original source, current receipt, both baseline objects/witnesses, each section's original VA/raw bytes/hash and all emitted symbol roles. `latest-verification.json` points to the canonical standalone receipt. This producer does not link the complete baseline or generate a BIN. A later fixed-original-VA image-fidelity fixture would still need an explicit NOT-FLASH-VALIDATED label and would not establish ROM, IRQ, physical-memory or OTA compatibility.

Read-only replay from the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-image-fidelity-2026-10-21/opaque-producer/check-image-only.py --check
```

The replay recomputes the original-minus-actual-storage difference, checks generated source/plan bytes, parses the retained actual objects and rechecks the rejected ELF fixtures and seal members. No source-exterior byte is synthesized; LOAD/file padding is not counted as existing source storage. No ROOT/D/frozen input or earlier sealed scope is modified, and no network, target execution, ISA emulation, hardware action or readiness claim occurs.
