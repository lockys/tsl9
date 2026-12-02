# ID2966 direct successors and finite nested dispatch

This sealed component captures 8,204 original instruction bytes and 817B of finite read-only carriers. C11 and C++17 produce the same RV32 object, and static relocation at the original model VAs reproduces every declared original byte. Standalone strict linking remains fatal on 102 undefined identities, representing 102 distinct original VAs. No target execution, emulation, hardware access or BIN generation occurred.

The original is ID2966 V4.1.60, 76,800B at model base `8000`, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The actual baseline receipt is `table-extension-2767800224b5423e908e515501c1a862/verification.json`, SHA256 `86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d`; its merged object is `4ce1796cef520fb8c94b62e078ae3538a58745200cde038037a35f679a8051b4`. All old315 allocations and old3,174 RELA remain the parent's baseline, not storage redefined by this module.

## Captured entries and shared storage

The initial66 root selection comes from actual unresolved RELA16/17/44/45 and original encoded targets, not symbol prefixes. The sealed triage gives 5,800 unique bytes / 1,941 instructions in67 fragments. D53C and E220 share `E220..E246` 38B, which is allocated once. The independently captured `EBAA..EBAC` 2B fragment is also allocated once. D53C's explicit edge to EBAA is preserved rather than truncated or replaced with a guessed return.

The E244 dispatch and its necessary nested cases add the exact contiguous delta `E246..EBAA`, 2,404B / 772 instructions, as one new code section. It excludes both known boundary fragments. Its72 unique case targets use true local instruction labels. Their shared case paths do not imply72 recovered original C functions.

The final layout has68 code sections and nine RO sections, totalling9,021 allocated bytes. There are66 captured-entry FUNC symbols, nine finite OBJECT carriers and nine original NOTYPE,size0 address views. Each FUNC size denotes only its actual entry fragment. The original C prototypes, whole-function extents, original object extents and ABI remain unknown.

No old315 storage or original66 storage is duplicated. The original66 triage remains unchanged. Its root-local holes and their global coverage ledger are not replaced by copied spans or zero filling. Only the separately proved finite case delta is added. There are no unencoded cross-section linear-fallthrough requirements in this component; original-VA placement still governs the numeric witness, and arbitrary fragment layout safety is not claimed.

## Five relative32 read domains

| Consumer JR | Table base | Index domain | Finite bytes |
| --- | --- | --- | ---: |
| `E244` | `1A13C` | `0..4` | 20 |
| `E27E` | `1A150` | `0..29` | 120 |
| `E826` | `1A1C8` | `0..82` | 332 |
| `E974` | `1A314` | `0..9` | 40 |
| `EA6C` | `1A33C` | `0..60` | 244 |

The independent proof pins the original guards, register/index arithmetic, PCREL base formation, word loads, base addition and JR instructions. It also follows all necessary targets and nested domains without a linear4K cutoff. Known direct guard-bypass scans are empty within actual315 code, the sealed66 and these cases. This is evidence for those guarded local paths, not a claim about arbitrary mid-block entry or every unanalysed byte in the image.

All189 original pre-JR targets are even and satisfy `raw_word = target - table_base` modulo2^32. Each source word starts at zero and has one same-site ADD32(35) target and one SUB32(39) base operand. The plan preserves both identities/addends, initial value and original word in `relative32_expressions`:

`final_u32 = (initial_u32 + target + target_addend - base - base_addend) mod 2^32`

Raw encoded deltas are not copied into their initial words. The 756 table bytes are deliberately zero before relocation and become the exact original bytes in the final witness. The five original `address_*` names remain NOTYPE,size0; separate OBJECT carriers describe only these finite read domains.

## Four literal byte-read domains

| Original base | Materialization / LBU | Index proof | Carrier bytes |
| --- | --- | --- | ---: |
| `1A4E4` | `10904 / 1091C` | `((LBU_u8 + 16) & 255) >> 4`, range0..15 | 16 |
| `1A518` | `10A5A / 10A64` | `(LBU_u8+1) signed REM15`, positive dividend1..256, result0..14 | 15 |
| `1A528` | `10A86 / 10A90` | same original positive signed-REM domain | 15 |
| `1A538` | `10AA4 / 10AAE` | same original positive signed-REM domain | 15 |

These61 literal bytes retain their exact original values before and after linking; they are not relative entries and are not zeroed. The gaps between the15B carriers remain unallocated. Original address identities stay NOTYPE,size0, with separate finite OBJECT carriers. No larger original array extent or alias relationship is inferred. The proofs assume the normal captured local path, with no call between normalization and read; arbitrary mid-block entry or code corruption is outside that claim.

The component has1,462 RELA:780 direct-control records,304 PCREL records in152 normal pairs (106 I-format,46 S-format), and378 relative32 operand records. Same-site multiplicity is retained as a list and checked with an exact normalized multiset. The parent's existing relative expressions and old code views are preserved separately.

## Dependencies and mixed address identities

Exactly102 standalone UND names correspond to102 distinct original VAs:47 direct-code obligations,21 new opaque materialized addresses, one preserved prior opaque identity, two mixed-use address identities and31 real providers outside this standalone component (29 other section-relative providers, the true RAM carrier and one old RAM address view).

The two new mixed identities are deliberately single NOTYPE UND symbols:

| Identity | Actual direct site | Actual PCREL materialization site |
| --- | --- | --- |
| `__tsl9v4160_address_ab02` | `E76A` | `AC4A` |
| `__tsl9v4160_address_137c0` | `13CBE` | `13CCC` |

Their direct and materialized uses are both recorded in `mixed_external_address_uses`; no C ABI or original type is inferred. They are not split into separate call/address names that inflate the identity count, and their undefined ELF types remain NOTYPE. A future captured body would need a real section/body helper while preserving these identities. Other unprovided calls, outward tails and materializations remain true UND obligations. In particular, address appearance alone does not turn D7A4/D7B0/D7BC/D7C8 or any other unproved address into a data-object provider.

All107 nonzero PCREL provider-offset sites refer to the actual35,160B RAM OBJECT. Its metadata role remains `existing_actual_RAM_carrier_address_reference`, not a new zero-size alias. The old RAM-view reference keeps its `data_address*` role. No new RAM storage/view is allocated. The128 GP-based access/address forms retain the fixed GP contract `20004000`, with unknown runtime contents.

There are no new old-code interior alias requirements or nonzero logical direct-control provider offsets. All normalized comparisons still evaluate actual `S+A` and expected `target_originalVA + addend`. Existing code-view names retain `existing_code_section_relative_view_no_storage` where referenced; this module does not redefine the parent's old12B7A view.

The five finite consumer domains are distinguished from seven remaining unique unknown transfers: AE6E,107D6,17A52,17B30,17B78,18262,18352. Prior ROM/runtime/IRQ obligations are preserved. Undefined-symbol closure would not prove those indirect pointer values or hardware ABI.

## Provenance and actual static audit

`cfg-proof.json` hard-pins the original66 triage (`2ce13b7a42809facbb708b8b8c0d3c341c3e57c018e16e2ac267bcf40d0c90f6`) and relationships (`4ddf6a4ecd948bf2b4f629790cb493251192ef01d139e3f10cc8fc9e89c4e479`). It binds the finite literal review (`f69148b2eb0ce52faffce5a11e0caf45dddbed12e54bd941e3aea2768c874a39`), dispatch proof (`005da8cfcea812c2aeef9729266a11cae25c7922f601050638756126dd415766`), dispatch relationships (`61ff1c0bfa224463b223fd22d5a4420e4a7915b84e6f30fe6dae715a0dbe188c`) and checker (`0e1b51db6c9aedd9268eec224500e2142ecc8f757de93d8aa2cdaa0ef5742258`), plus the actual baseline ELF and supporting metadata. No old proof or frozen verifier was edited.

Recompute locally in order: `python prepare-proof.py`, `python generate-direct-successors.py`, `python audit-direct-successors.py`. The inspector checks exact allocated sections/bytes, all global definitions/types/sizes/offsets, the exact UND set, complete raw direct/PCREL coverage, relative-expression multiplicity and all final original bytes. The literal representation uses original bytes; only declared relative-word sites use initial zeros. Strict linking rejects all102 UND. The numeric-address witness is a byte check, not provider implementation or firmware.

Each language rejects23 actual ELF counterfixtures: removed control relocation, changed PCREL LOW addend; SUB32 removed/changed to ADD32/changed addend; changed ADD32 target addend; an extra cancelling ADD/SUB pair at one site; nonzero initial word; raw-delta double encoding; real captured FUNC changed only to SHN_ABS; all nine defined NOTYPE address views changed only to FUNC; both mixed UND addresses changed only to FUNC; a standalone-missing callee supplied only as numeric ABS FUNC; and an unproved zero-byte code allocation. The cancelling-pair object has four same-site RELA, unchanged initial allocated bytes and identical final allocated bytes, but is rejected by exact multiplicity. All fixture paths/hashes and mutated-symbol metadata are reopened from the actual files.

Final receipt: `build/32e5d12054384140a97f78fc340342b4/verification.json`, SHA256 `f8292f63d8ca4f33c2d382dd46512cdb742c65f0d8d818ce4b81307082c3636a`. C/C++ object SHA256 `193d10e08206c991dd79010e2cbe4683c85dee1a876fd27fd8c9b2a8d3d304b8`; numeric witness SHA256 `289f100dabee86cf66dc865ae5927d6fe457d57d4618a848e96128f32f3385ec`.

The earlier `build/98b30815824843879432acd72092a66e/` receipt/object is retained as a superseded draft. It had104 UND names because AB02 and137C0 each used two names for the same original VA. No core inputs had been sealed then. The final canonical-identity run above replaces that draft without overwriting its actual build artifacts.

## Sealed pins

| File | SHA256 |
| --- | --- |
| `src/direct_successors_native.c` | `5b09e6410f01a136a95f12fcbee5b929a62341e6c02037c39aaedb4d57ae5ce7` |
| `src/direct_successors_native.h` | `ce6b3ba60f1d0efaf7e8edf869a2dab6d5c12dba042bc3e9370fa650415beb92` |
| `plan.json` | `9d52dd3e73cb0b7cf5e7a606853188acd2f127030da885653927af9ca32f4f4b` |
| `cfg-proof.json` | `c5ba73c0606d808d86932a951f0e9dbfbf0ae3f18397d5c52798d776b59a6ba4` |
| `prepare-proof.py` | `3e9c91d54e8a91d6c7c84482c9720ed936fefb1da93371a03a14b01646f2460f` |
| `generate-direct-successors.py` | `d91e7f89bf089ce47daa8608456689504911c5a268c66c8d392b0079ba840f25` |
| `audit-direct-successors.py` | `dbd109166d6128916dc323095e0609db25f64635ee291113623f2132f3aad57d` |

All writes were confined to this new native directory, with the earlier triage separately sealed in its authorized sibling directory. ROOT/experiment, D, publication files, old scopes and frozen verifiers were not modified. Static native-component evidence does not establish physical-device or OTA readiness. Writes stop after final hash/fixture readback.
