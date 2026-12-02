# R80 independent BLE overlap contract

Conditional metadata-only proposal. The candidate1A2D0..1A8F4 view and physical read domain belong to the independent source-domain worker. This task did not read new BIN/canonical data/ROM/identity payload, run a producer/compiler/r2/target/emulator, access network, or modify D/product/old seals. No payload admission or physical/object-extent claim is made here.

## Exact current baseline

D: C:/Users/locky/Documents/projects/re-tsl9. export-manifest.json SHA-256fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94; verification-r79.json SHA-25614002f1d71d82576dc6b09ffff8bb3391059f714d4441c9797d3e6498cc9f656. The actual C and C++ known-memory.o bytes are identical, SHA-2561a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc. Both coalesced-platform.o bytes are identical, SHA-256b606f15097b90f0d17c56a8a42f48c47da4028d1d2561ff21504b8ec672f8241. Both metadata parses independently agree.

A18C is274B,1A18C..1A29E. The1024B group isA76C,1A76C..1AB6C. This corrects an earlier message premise, without modifying the old layout.

## Proposed one physical union

| Quantity | Exact result |
|---|---|
| Conditional original selected view | 1A2D0..1A8F4,1572B |
| Existing allocation inside that view | 1520B |
| New prefix | 1A2D0..1A300,48B |
| New internal gap | 1A338..1A33C,4B |
| New physical bytes | 52B |
| Eight old owners, full allocation | 2152B |
| Minimum complete union | 1A2D0..1AB6C,2204B |
| Already-retained right suffix beyond candidate | 1A8F4..1AB6C,632B |

Do not truncate the right suffix: __tsl9_rf_queue_lookup remains its complete1024B view and __tsl9_opaque_address_1a7c8 remains512B. New52B must come only from the explicitly admitted original source view after review; neither gap may be invented or zero-filled.

| Old output owner | Original interval, half open | Bytes | New offset |
|---|---|---:|---:|
| .tsl9_ro_0001a300 | 0x1a300..0x1a30c | 12 | 48 |
| .tsl9_ro_0001a30c | 0x1a30c..0x1a318 | 12 | 60 |
| .tsl9_ro_0001a318 | 0x1a318..0x1a334 | 28 | 72 |
| .tsl9_ro_0001a334 | 0x1a334..0x1a338 | 4 | 100 |
| .tsl9_ro_0001a33c | 0x1a33c..0x1a358 | 28 | 108 |
| .tsl9_ro_0001a358 | 0x1a358..0x1a378 | 32 | 136 |
| .tsl9_ro_0001a378 | 0x1a378..0x1a76c | 1012 | 168 |
| .tsl9_ro_0001a76c | 0x1a76c..0x1ab6c | 1024 | 1180 |

## Flatten once from leaf input objects

Keep the existing lookup C and callback C/H definitions intact. The seven simple RO owners have seven existing leaf sections; the A76C composite group has six leaf parts. Use those13 leaves plus the two new gap sections in one15-part union. Do not KEEP the same-pass output .rodata.tsl9_r78_union_1a76c as an input; do not link the already-coalesced platform back to fabricate flattened parts. Build the new union from the existing uncoalesced input objects in the active producer pipeline.

| Leaf input | Original interval | Bytes | New offset |
|---|---|---:|---:|
| NEW: exact admitted original bytes only | 0x1a2d0..0x1a300 | 48 | 0 |
| .rodata.tsl9_r79_callback_1a300 | 0x1a300..0x1a30c | 12 | 48 |
| .rodata.tsl9_r79_callback_1a30c | 0x1a30c..0x1a318 | 12 | 60 |
| .rodata.tsl9_mode_table_1a318 | 0x1a318..0x1a334 | 28 | 72 |
| .rodata.tsl9_ro_window_1a334 | 0x1a334..0x1a338 | 4 | 100 |
| NEW: exact admitted original bytes only | 0x1a338..0x1a33c | 4 | 104 |
| .rodata.tsl9_dispatch_mode_table_1a33c | 0x1a33c..0x1a358 | 28 | 108 |
| .rodata.tsl9_dispatch_bits_table_1a358 | 0x1a358..0x1a378 | 32 | 136 |
| .rodata.tsl9_service_table_1a378 | 0x1a378..0x1a76c | 1012 | 168 |
| .rodata.tsl9_r78_fragment_1a76c | 0x1a76c..0x1a788 | 28 | 1180 |
| .rodata.__tsl9_jump_table_1a788 | 0x1a788..0x1a7a0 | 24 | 1208 |
| .rodata.tsl9_ro_window_1a7a0 | 0x1a7a0..0x1a7b5 | 21 | 1232 |
| .rodata.tsl9_r78_fragment_1a7b5 | 0x1a7b5..0x1a7d0 | 27 | 1253 |
| .rodata.tsl9_ro_window_1a7d0 | 0x1a7d0..0x1a7e0 | 16 | 1280 |
| .rodata.tsl9_r78_fragment_1a7e0 | 0x1a7e0..0x1ab6c | 908 | 1296 |

All leaves and gaps are contiguous and disjoint at their exact source offsets. Existing alignment is preserved; the proposed base is4-byte aligned. The newly named view has offset0/size1572 inside the2204B backing, not a second1572B allocation.

## Symbols, relocations and initializer

contract.json lists all41 affected symbol records:20 named OBJECTs,13 named mapping NOTYPEs,8 anonymous SECTION carriers. Preserve the33 named records with binding, visibility, type, size and original-VA meaning. Map old owner-relative values to oldVA−1A2D0. Archive all eight old section views; a merged SECTION carrier may replace their anonymous carriers without a duplicate physical allocation. No current RELA references those eight anonymous carriers, so no SECTION-target addend migration is needed in this exact baseline.

567 existing RELAs have places inside the eight old owners; rebase their r_offset while keeping original P.295 existing RELAs reference symbols owned by those sections; their named symbol values move with owner offset while preserving defined S+A. These sets are not assumed disjoint. All5654 RELAs, including untouched code, are retained in preservation-ledger.json with type, symbol, addend, old P and proposed offset/owner. Defined mapped targets pass integer P/S+A equality; undefined or absolute targets retain their existing symbolic identities/addends. This arithmetic is not a linker or target execution result.

All771 FUNC identities remain unaffected; no affected owner contains a FUNC. A18C and its48 R79 ADD32/SUB32 relocations for the68B/28B tables remain completely outside the merge. Retain both resolved table meanings and all code references.

Initializer __tsl9_data_load has a single136B view at1A7E0, inside the908B leaf .rodata.tsl9_r78_fragment_1a7e0. It becomes offset1296 in the new union. Do not re-emit .rodata.tsl9_init_image or .tsl9_runtime_initializer as an extra physical section. This task checks one current view/physical ownership, not physical stack/RAM correctness.

## Conditional final counts

| Metric | Current | If admitted and merged exactly |
|---|---:|---:|
| Platform allocated sections | 677 | 670 |
| Memory allocated sections | 675 | 668 |
| Readonly bytes | 4633 | 4685 |
| RELA records | 5654 | 5654 |
| FUNC names | 771 | 771 |
| UND | 4 | 3 |

With two new gap input sections, platform count is677+2−10 consumed inputs+1 union=670. The memory owner mapping is675−8+1=668. No standalone gap sections remain allocated after coalescing.

Only after explicit data admission, define __tsl9_ble_event_ro_1a2d0 as the1572B view at new offset0. Its existing HI20 relocation is at11EB8; retain that relocation and the associated PC-relative pair. Do not manufacture an absolute-PC provider or erase the UND/ref first. The remaining19D10 opaque, resident ROM entry and stack UND remain strict-link fatal.

## Checks and evidence limits

`node check-overlap.cjs` reads the pinned R79 destination metadata and emits this conditional contract and a full ELF metadata preservation ledger. It runs no producer, compiler, r2, target or emulator. check.json PASS means only the bounded interval, C/C++ metadata equality, symbol mapping and integer relocation invariants passed.

The domain worker supplies the source-level comparison bound and its callee-saved/valid-pointer/stack/count premises. Its independently sealed proposal is8407743eba751f4d9214c710aaee57c0e31f55c0749c35e64d68ece1777f1562(parent supplied; not reanalysed here). The candidate header uint32_t length does not itself document byte units or absence of overread: those remain model premises. Physical ROM consumption, true original object extent, root/RAM/IRQ/stack/final VMA/LMA, hardware identity and original OTA remain unproved. A future admitted producer must independently verify overlapping original bytes and resolved relocation values; this metadata contract does not substitute for that check.
