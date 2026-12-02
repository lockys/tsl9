# ID2966 finite table cases: sealed native component

This component captures 1,968 original instruction bytes and three finite relative32 read domains totalling 88 bytes. C11 and C++17 compile to the same RV32 relocatable object. It supplies 13 captured case-entry FUNC views, three finite OBJECT carriers and the three original address identities as NOTYPE,size0 views. It does not infer the original C ABI or complete original function/object extents.

The authoritative input is ID2966 V4.1.60, 76,800 bytes, model base `0x8000`, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The old storage baseline is `extension-21c482fa6a114710b2f38cb4d082fa10/verification.json`, SHA256 `f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912`. Its actual merged object is pinned as `31c8aaffed8c0cbd0e5655edd8834b0786e5890f0b79d868e909c3881f375dd1`.

## Captured storage and boundaries

| Original interval, end exclusive | Role | Bytes |
| --- | --- | ---: |
| `12B58..12B7A` | Case-local instruction union | 34 |
| `12B82..12BC8` | Case-local instruction union, shared tails stored once | 70 |
| `14D52..1549A` | Case-local instruction union including proved nested dispatch cases | 1,864 |
| `1A680..1A69C` | Seven relative32 entries, six unique top-level targets | 28 |
| `1A6B8..1A6D4` | Seven relative32 entries, seven unique top-level targets | 28 |
| `1A6D4..1A6F4` | Eight relative32 entries, six unique nested targets | 32 |

All 683 captured instructions have raw-bit and r2 boundary evidence in the sealed independent triage. There are no allocated holes, overlapping old allocations, instruction-budget cutoffs or remaining indirect sites in this new case-local view. This does not close the whole program: external direct edges remain obligations, and callee return is assumed only to identify a caller-local continuation. The 14D cases are not asserted to form one original handler/function.

The nested consumer is the original sequence starting with unsigned byte load `1534A`, computing `(u8[initial_s0+5] >> 2) & 7`, loading from `1A6D4`, adding the table base and jumping at `15362`. Its necessary finite targets fill the previously unvisited 86 bytes `15364..153BA`. The new capture follows the independent proof; it does not repeat or modify the previously sealed two-table proof. Original object extent beyond each finite read domain remains unknown.

The 13 `__tsl9v4160_table_case_*` FUNC names identify captured entries. Each FUNC size is explicitly the entry-to-end interval of its shared physical fragment. Overlapping FUNC views refer to the same stored bytes. Those sizes are not reconstructed original C function extents. The nested targets have local instruction labels and do not require invented C-callable prototypes.

## Symbolic relative words and relocation contract

Each original encoded table word is rebuilt from initial word zero, one `R_RISCV_ADD32` (35) target operand, and one same-site `R_RISCV_SUB32` (39) table-base operand:

`final_u32 = (initial_u32 + (target + target_addend) - (base + base_addend)) mod 2^32`

The 22 source words are initially zero. Copying an original encoded delta into the initial word would encode it twice and is forbidden by the inspector. The pre-relocation table bytes therefore deliberately differ from the original encoded table bytes; the final numeric-address witness must reproduce all 88 original table bytes exactly. Code instruction bytes are checked against the original both before and after relocation.

`plan.json` retains all 266 RELA records as a list: 216 direct-control relocations, six PCREL records in three normal I-format HI/LOW pairs, and 44 relative32 operand records. The 22 `relative32_expressions` rows explicitly declare section, offset, original word PC/value, initial value, both operand symbols, original provider VAs and addends. Same-site multiplicity is part of the contract. There are no nonzero control-provider addends in this component. Arbitrary placement/range safety is not claimed; the original-VA witness is the byte check.

Original `__tsl9v4160_address_1a680`, `__tsl9v4160_address_1a6b8` and new `__tsl9v4160_address_1a6d4` stay NOTYPE,size0, in their actual RO sections. Separate `__tsl9v4160_relative_table_*` OBJECT carriers have sizes 28, 28 and 32. No interpretation of the original source-language object type or larger extent is implied.

## Dependencies and old cold-fragment view

The standalone object has exactly 75 undefined identities: 69 new direct-code obligations, four actual providers in the old component, one old cold-section view and one opaque materialized address `1069E`. The latter is formed at `15184/15188` and `1523A/1523E`; it remains an address with unknown referent type/extent. It is not promoted to a code or data provider.

The old tail `12B7A..12B82` already has real storage in `.text.tsl9v4160.direct_expansion_12b7a`, eight bytes, SHA256 `a90ad0c41ec1115be04ef06ecfa20ff05dc3492f06406c44f7f7d9f3fde8abed`. This module leaves `__tsl9v4160_existing_code_12b7a` undefined. `existing_code_views` requests a NOTYPE,size0 alias at offset zero of that existing section, with old CFG owner `12B24`, SHA256 `7426eb0c195c7f855997df6b07348ba4d0e189cfc92c5a7c10bbdbead1d27265`, and instruction-boundary bytes `f240`. The parent may bind it inside the real old section. A numeric ABS assignment is not an implementation. This module allocates no duplicate old tail.

The 14 GP-relative access/materialization sites retain the fixed GP contract `20004000`. Their nine numeric addresses are within the existing 35,160-byte RAM carrier; no new RAM allocation or alias is introduced here. Carrier membership does not establish current memory values or original ABI.

## Actual host audit

Run `python prepare-proof.py`, `python generate-table-cases.py`, then `python audit-table-cases.py` in this folder to reproduce host evidence. The proof binds the independent triage/relationships and old instruction boundary hashes; the audit binds the original firmware, actual old baseline object, all new storage, symbol types/offsets, complete raw direct-control/PCREL coverage and exact normalized RELA multiset. Existing frozen verifiers and synthetic contract studies were not changed.

Final receipt: `build/9f1b3b0b3dd94daebac81aeb745c4ebd/verification.json`, SHA256 `bbe6d1e87322705481b0b3786f2079620f7aac1ef0e9721d16436030316cbdf4`. C/C++ object SHA256 is `483fdf0cf556939ab2a4740e8e5210d9c9d0aae7af757981a2a9e5d77245f57e`; their numeric witness SHA256 is `e4b253e8a3e0cf7ef34c091db8dc015650d31502c6f7e2d11306b408cbaa0c75`. Strict final linking rejects all 75 unresolved identities. Numeric witness bindings are not actual providers or a firmware image.

Each language's same inspector rejects 16 actual ELF counterfixtures:

- Removed direct-control relocation or changed PCREL LOW addend.
- SUB32 removed, changed to ADD32, or given a changed addend; ADD32 target addend changed.
- An extra cancelling ADD32(target)/SUB32(target) pair at one word. This actual fixture contains four same-site RELA records, retains every pre-relocation allocated byte, and links to every identical allocated final byte. The normalized exact-multiset gate still rejects its multiplicity.
- Nonzero initial relative word and original-delta double encoding.
- A real captured FUNC with only its actual `st_shndx` changed to SHN_ABS, preserving value, type, size and section bytes.
- Each of the three original NOTYPE table aliases with only `st_type` changed to FUNC, preserving section/value/size.
- Standalone-missing callee supplied only as an ABS FUNC numeric symbol. The selected callee has a real provider outside this standalone component; that is the provider the integration must use.
- The old code-view name supplied only as an ABS NOTYPE numeric symbol, and an extra unproved zero-byte code allocation.

Serialized fixture paths and hashes are reopened and compared with the actual files. Mutated-symbol metadata is checked against each actual fixture, avoiding reuse of loop-variable paths. The multiplicity fixture independently passes the final-byte-equality check before the same object inspector rejects it; rejection is not based on a whole-file hash allowlist.

## Sealed pins and limits

| File | SHA256 |
| --- | --- |
| `src/table_cases_native.c` | `3b7ca0b94ccfc8150f969fe0ccb7d810dc6aeccc97b756ee92abfdb6aba679f1` |
| `src/table_cases_native.h` | `d9c983d3519ef4a1235c57f43b355646a115f56a61fbf2d8e76d6b32c8bb29d0` |
| `plan.json` | `110ac8e148cddf0a04a59045853fb3a348e220eb8f78a7a06d0064dc016b00e0` |
| `cfg-proof.json` | `4f764d88001bbd99d77f438dd8a5a547fba9ab54cd3245cf9c2624e4efc2f26d` |
| `prepare-proof.py` | `0a86e4d6232caea55c657e7c2b677a3d518c44fc11528ee3194fedbf0cc0e49c` |
| `generate-table-cases.py` | `a6fc21b603fa1437f594ea9fac879f5aa3b9e14741fdecb426498aa883afac78` |
| `audit-table-cases.py` | `09a11d4f11708ff0ab789dcc574e1a4c6d60409990fd760b3ec66acd8a7b5228` |

No target instructions were executed or emulated. No network/hardware operation or BIN generation occurred. New and prior unknown runtime/IRQ/ROM/provider obligations remain; this is static native-component evidence, not device or OTA readiness. All writes were confined to this new `native/` scope; D, parent experiment sources, publication checkout, old sealed proofs and frozen generic verifiers were not modified. Scope writes stop after the final readback.
