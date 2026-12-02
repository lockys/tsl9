# ID2966 post-table code and finite dispatch cases

This sealed component provides 13,446 original instruction bytes and 256 bytes of finite relative32 table carriers. C11 and C++17 produce the same RV32 object and reproduce all declared original bytes after static relocation at the original model VAs. Strict standalone linking fails on exactly 113 undefined identities. No target instructions were executed or emulated, and no BIN was generated.

The source is ID2966 V4.1.60, 76,800B, model base `8000`, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The actual baseline is `table-extension-1b1d208c38b248898a845717c0917c98/verification.json`, SHA256 `f00e6bfa2153423a262544d03642b7b290b87fe5328295d1b2f7b0d4e550f360`, with 226 allocations and 1,559 RELA. Its actual merged object is `6e588f4185a508d00c9eb3486b55182e78804f816bd30700fdfc6a45fa084981`.

## Physical storage and entry identities

The initial capture uses all 69 actual direct-UND roots from the sealed post-table inventory, plus the separately proved `1069E..106C0` 34B body. Those original 70 entries retain their 78 physical code fragments and 12,468B of storage. Their root-local holes are not copied or zero-filled.

The independent indirect review proves four finite dispatch domains and follows their necessary cases until already known code. Its 64 words select 49 unique targets: three already belonged to the original70 view and 46 were new case targets. Their union adds 978B / 293 instructions in seven new code sections:

| New original interval, end exclusive | Bytes |
| --- | ---: |
| `C184..C194` | 16 |
| `C1BE..C27A` | 188 |
| `C2A6..C2B6` | 16 |
| `C2C0..C308` | 72 |
| `C318..C35A` | 66 |
| `DC00..DC22` | 34 |
| `DC36..DE80` | 586 |

`C318..C35A` extends beyond the original BD88 inventory span; it is included because the finite case CFG reaches it, not because a guessed handler size includes it. All overlapping case paths and shared tails use the same physical bytes once. No old226 allocation or original70 byte is reallocated. The other split roots' gaps remain outside this component. Original root-local gap counts must not be equated with globally absent bytes: the sealed inventory separately records coverage by other roots and old storage.

There are 85 code sections, four RO sections and 13,702 total allocated bytes. The 70 FUNC symbols describe their actual entry fragments only. The new case targets use true instruction-local labels; they are not declared to be 46 recovered original C functions. No original prototype, ABI or whole-function extent is inferred.

Original `__tsl9v4160_address_1069e` remains NOTYPE,size0 in its real code section, co-located with the separate FUNC helper `__tsl9v4160_captured_body_1069e` of size34. Its sole direct call `106A8 -> ED00` remains an external obligation. The four table address names also remain NOTYPE,size0, with separate finite OBJECT carriers. Total defined globals are 70 FUNC, four OBJECT and five NOTYPE views.

## Finite relative32 carriers

| Consumer JR | Guard | Base / address identity | Index domain | Carrier bytes |
| --- | --- | --- | --- | ---: |
| `C158` | `C144` | `19E08` | `0..17` | 72 |
| `C1BC` | `C1A8` | `19E50` | `0..10` | 44 |
| `C2A4` | `C290` | `19E7C` | `0..10` | 44 |
| `DBFE` | `DBEA` | `1A0DC` | `0..23` | 96 |

The proof pins original guards, byte-valued source loads, subtract/index arithmetic, PCREL bases, table loads and JR sequences. All 64 original pre-JR target addresses are even, and every original word equals `target - base` modulo 2^32 without dropping a low bit. This is a finite consumer-local domain, not a claim about a larger original source-language object.

Every source table word starts at zero and owns one same-site `R_RISCV_ADD32` (35) target operand and one `R_RISCV_SUB32` (39) table-base operand. The expression is:

`final_u32 = (initial_u32 + target + target_addend - base - base_addend) mod 2^32`

The 64 `relative32_expressions` rows explicitly preserve both operand identities/addends and the original encoded word. Raw original deltas are not copied into the initial word; doing so would encode the delta twice. Code bytes are original before relocation; table bytes are initially zero and must become the original 256 encoded bytes after relocation.

The plan contains 1,615 RELA as a list: 945 direct-control records, 542 normal PCREL records in 271 pairs (194 I-format, 77 S-format), and 128 relative32 operand records. Same-site multiplicity is retained and checked by an exact normalized multiset. The old component's 22 expressions and old code view are not redefined here; the parent's composite retains them.

## Fixed-layout and dependency contracts

Five cross-section fallthroughs require original-VA adjacency: `C190 -> C194`, `C276 -> C27A`, `C2B2 -> C2B6`, `C304 -> C308`, `DC1E -> DC22`. They have no immediate field to relocate. `fixed_layout_fallthrough_contracts` records them explicitly; arbitrary fragment placement is not claimed safe.

The branch at `C2A8` targets the true local instruction label at `C19C`, which is offset8 in the captured `C194` section. It uses no numeric ABS provider or neighbouring FUNC from another physical section. The actual ELF normalization evaluates its section-relative symbol value/addend. All comparisons use `S+A` and planned `target_originalVA + addend`; direct-control logical label references in this plan need no nonzero provider addend.

Standalone113 UND identities comprise 66 unprovided direct-code entries, 28 new opaque materialized addresses, two preserved prior opaque identities and 17 real providers supplied by the parent (14 other section-relative providers, two existing RAM address views and the true RAM carrier). New finite-case calls to `D8E2` and `D90E` are real UND code obligations. `D7A4`, `D7B0`, `D7BC`, `D7C8` remain address-only materializations with unknown referent types/extents and ABI; they are not assigned guessed data bodies.

There are 217 actual PCREL HI-site references to `__tsl9v4160_ram + nonzero_offset`, including the original210. The true 35,160B RAM OBJECT retains role `existing_actual_RAM_carrier_address_reference`, not a new data alias. The two old NOTYPE0 RAM-view references keep roles beginning `data_address`, so the parent preserves existing views. No new RAM storage or alias is required. There are also 184 GP-based access/address forms under the original GP contract `20004000`; their numeric addresses are recorded, while runtime contents remain unknown.

This module introduces no new `existing_code_views`. If an actual preexisting `__tsl9v4160_existing_code_*` view is referenced, the producer preserves role `existing_code_section_relative_view_no_storage`. The old `12B7A` view remains the parent's original real-section binding, not a new ABS definition.

The four proved dispatch sites are distinguished from six remaining unknown transfers. Five use an unknown target loaded from numeric ROM slot `4004C`; `10846` invokes an input callback with no proved finite domain. Other prior runtime/ROM/IRQ obligations are preserved. Neither an undefined-symbol count nor exact static bytes proves those pointer values or the physical device ABI.

## Evidence and actual audit

`cfg-proof.json` binds the sealed69 triage (`9a215f393bfec8e0242c4da72342d07b6d7f848cb3d5ad20cfce45eb51d18a80`), relationships (`9b995598622e39a9c98f5ccee1ee34106c6607b6383b2199d0d5372e31f4329e`), 1069E follow-up (`3299b501c130184f8984ca7350eaa803cd74b2b274153711b19f0496eaaa0353`) and actual old ELF. It also hard-pins the independent finite-dispatch `review.json` (`16966e22b07f198f61c57e3f97c5c0e05250e54711a5eb7a02979bde31ca263c`), relationships (`4bf87903d4d4e1be8307f47f65a50c5453e1c9d2bbdd926e3998d2df747238c1`) and checker (`58b6d74dc4bd243a3c52166fd7570d604c988b2d3af6fc6bccfc5d0143c1156d`). No old proof or frozen verifier was edited.

Recompute offline in order: `python prepare-proof.py`, `python generate-post-table-code.py`, `python audit-post-table-code.py`. The host audit checks exact code/table pre-relocation representations, every global type/size/section offset, no extra allocated storage, exact UND set, raw direct/PCREL coverage, semantic normalized RELA multiplicity and all original final bytes. The numeric-address witness is expressly not firmware or a provider implementation. Strict linking remains fatal on all113 UND.

Each language rejects 17 actual ELF counterfixtures: removed control relocation, changed PCREL LOW addend; removed/changed SUB32, changed SUB/ADD addend; extra same-site cancelling ADD/SUB pair; nonzero initial relative word; raw-delta double encoding; real captured FUNC changed only to SHN_ABS; each of five original NOTYPE address views changed only to FUNC; a standalone-missing callee supplied only as ABS FUNC; and unproved zero-byte code storage. The cancelling-pair object has four RELA at one word and links to all identical allocated bytes, but still fails exact multiplicity. Typed-view, captured-ABS and missing-callee-ABS fixture metadata is reread from each actual path and hash, not reused loop variables.

Final receipt: `build/2e2904b4f70c47fab5598294de92c8ce/verification.json`, SHA256 `e103e06c94de8b0bc24a69bb60142981680db99210a959f9c430d33c3cf27c20`. C/C++ object SHA256 `825df2fa1f1ac321e2c49389911d0c8a41cfc4f4db49465642f4a09525099807`; numeric witness SHA256 `190c116dfb468853788018223815ca379565b8edd5051a8b337a344bd4742a29`.

## Sealed pins

| File | SHA256 |
| --- | --- |
| `src/post_table_code_native.c` | `0f9644265eaeca6bff97b9d15e2ee0ade6ae9e213a29a3e015a29bd6b386a85a` |
| `src/post_table_code_native.h` | `1ed1bc3ada374c70cc2958ba125f98270827a9712b264611f243face4b07be57` |
| `plan.json` | `8a1a25c8eb9d2da382a145320efda08dcef1976258d24e92f3b6196ef3839eaf` |
| `cfg-proof.json` | `0ca58cd57b4a8b44dfd04ca9a157d1d2974fbb30136533dda93ee5140bd7e1eb` |
| `prepare-proof.py` | `b3663f105a64ba41e423f224b6e202b3f9adcaaccc22e13b44941be6131ca86f` |
| `generate-post-table-code.py` | `a532250d61feb00b41132e9b9703e510a9610dc68ef96bcdef059a5e70ac48ac` |
| `audit-post-table-code.py` | `5320b18fbacada0b1db189b187bb4ef99eb57b9dc6e0b790bea1ed9391c11d67` |

All writes were confined to this new native scope. ROOT/experiment, D, publication files, old sealed scopes and synthetic tool-contract evidence were not modified. Static compilation and address-witness equality do not establish target/OTA readiness. Writes stop after final hash and fixture readback.
