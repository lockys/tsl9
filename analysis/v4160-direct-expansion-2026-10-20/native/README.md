# ID2966 complete current direct-frontier expansion

**71/71 current direct UND entries captured: 4932 B, 73 physical sections, 71 entry FUNC symbols, 311 relocations, 73 standalone UND names at 73 distinct numeric addresses.** C11/C++17 objects are identical; all original bytes match before relocations and after fixed-original-VA numeric witness linking. No native target execution, CPU emulation, network, hardware or final BIN was performed. Only this new native scope was written; sealed older scopes, experiment, D and publication checkout were not modified.

## Authoritative inputs and partition

Fixed source `ID-2966-V4.1.60-decoded.bin`, 76800 B, base8000, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.

Current frontier specification: experiment `evidence/frontier-integration.json`, exactly71 `call_*` UND entries. Actual baseline receipt `build/extension-3218cddfb4a445f7b6bc48cbcea9144f/verification.json`, SHA256 `c24635aae7a2ef36f8322e313a5fb5f8eec85d9976a1c41d2e4c06a3133ddefc`, 63 real allocations. Its actual integrated ELF and section-relative symbol table are pinned and used to choose existing provider names.

68 graphs reuse the sealed raw-bit/r2 inventory SHA `90d0811af197fb1ecacbd830bd03cee48a09e8ebaa4139536c763e7ac6274583`; every reused instruction is checked again against the authoritative source and raw flow decoder. Three additional entries were freshly checked with raw bits and r2:18F56 (50B),19106 (30B),19B56 (126B). All71 requested entries are included, including the17 previous difficult graphs. No first-RET truncation or recursive unbounded closure is used. Calls are recorded with a continuation assumption; the inventory does not prove an unknown callee returns or follows a guessed ABI.

The union of reachable instruction bytes is partitioned at real gaps and entry boundaries. Each physical byte appears once. There is no overlap with63 actual baseline allocations and no conflicting instruction boundary. Two remaining cold sections contain only proved reachable instructions; no gap is zero-filled or copied as opaque padding.

| Entry | Actual FUNC size | Bounded reachable bytes | Original span | Unallocated holes | Cold section |
|---|---:|---:|---:|---:|---|
| `12B24` | 52 | 60 | 94 | 34 | `.text.tsl9v4160.direct_expansion_12b7a` |
| `14D2E` | 36 | 48 | 1912 | 1864 | `.text.tsl9v4160.direct_expansion_1549a` |

All71 ELF FUNC `st_size` values cover **only their entry's actual physical fragment**, even when a later external edge or cold fragment belongs to the same bounded local graph. No size is represented as a proved complete original C function extent. Cold fragments have code-section/local-label identity without invented C prototypes or independent source function types.

## Local dispatch supplement for8520

Independent static certificate `../dispatch-review/proof.json`, SHA `652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9`, checker SHA `8f7469d2232fa74fb4fdf59a0010e5ec9ece43acc0abde986289bfaba9f0ea9c`. The certificate is hash-bound and its source hash,168B span,62B table, finite target domains and local link address are checked; its checker is not a CPU interpreter and was not run as firmware.

The original sealed subgraph is preserved separately from16 newly reachable instructions. A fresh r2 check verifies all55 instruction boundaries in8520..85C8.855A..8598 contains15 actual32-bit `SB a1,offset(a4)` instructions (offset14 down to0), then2-byte RET8596. Table SHA `125333b74697d6139fe68f57c01e0f53ca7cea2a17c957051d7b98efd8fa0de0`.

The certified8556 JR domain is855A..8596 step4 from a2=0..15. The certified85B6 JALR domain is855A..8592 step4 from a5=1..15, with link RA85BA. Caller unsigned guards/mask and absence of relevant clobbers are independently certified. These are local computed targets, not external UND callees. The table RET has a local return to85BA only for the linked second-dispatch context; otherwise it uses incoming RA. The proof does not invent a universal return edge or original C ABI.

8550 and85AE remain two distinct AUIPC self-PC anchors. Their immediate upper bits are0; their following C.ADD and indirect-immediate instructions consume the original PC base. Each receives **one self-PC R_RISCV_PCREL_HI20**, with no LOW relocation. The plan records full original context, original PC values, finite local target sets and the certificate digest. Witness placement stays at original VA; arbitrary independently moved-fragment safety is not claimed. Other unknown indirect target domains and two unallocated gaps remain open.

## Relocations and symbol identity

311 RELA =181 direct/control (JAL67, BRANCH39, RVC_JUMP27, RVC_BRANCH48) +64 ordinary PCREL pairs (HI64, LO_I55, LO_S9) +2 self-HI. Every ordinary LOW refers to its own high-instruction anchor. The standalone audit reconstructs the exact relocation key set and target numeric addresses from source bits independently, including target+addend.

36 actual PCREL references use nonzero addends to the **real existing RAM OBJECT carrier** `__tsl9v4160_ram` at20004000,size35160;30 distinct RAM target records are retained. There is no nonzero direct-control relocation or old-code interior reference in this component. The carrier role is `existing_actual_RAM_carrier_address_reference`, never a data-address alias. Ten pre-existing zero-size NOTYPE RAM views retain their true section-relative identity and a `data_address...` role, includingC8AC/C8AE, so metadata merging does not erase the parent's required view obligations. No new RAM storage, alias, initialized value or runtime contents are supplied.

Existing canonical names are reused.178EA→17666 and19BA8→197B8 retain original `__tsl9v4160_address_*` identities; their ledger includes both pinned prior materialized-address use and current direct-control use. New13346 first appears as a materialized address and later as a direct-control target; it likewise stays one UND identity with both uses. A name prefix is not a semantic classification or an implemented code body. The plan records reference roles, pinned prior role evidence, actual existing provider contracts and exact numeric addresses.

73 standalone UND categories:

| Role | Symbols |
|---|---:|
| data_address_only_reference_existing_section_relative_view_no_storage_or_value_provider | 10 |
| existing_actual_RAM_carrier_address_reference | 1 |
| existing_actual_section_relative_provider_reference | 3 |
| opaque_materialized_address_no_extent_or_type_provider | 13 |
| prior_opaque_address_identity_preserved | 2 |
| unprovided_direct_code_entry | 44 |

Some standalone UND symbols refer to real providers in the existing parent object; the parent must supply those actual sections/symbols. Others remain unknown direct-code, resident, or materialized-address obligations. No numeric address witness is a provider, and no opaque address is silently upgraded to an implemented FUNC/data object. The73 standalone count is not the final composite unresolved count.

88 indirect transfer sites are recorded; the two computed dispatch sites above have proved finite local domains, while other actual pointer values/target bodies and runtime behavior remain unproved. GP-relative memory operations retain GP20004000 and original bits. Static conditional reset initialization does not establish later runtime contents. IRQ ABI, physical platform and OTA readiness remain false.

## Static audit and countercases

Host-only reproduction in this new scope: `python review-expansion.py`, `python generate-expansion.py`, `python audit-expansion.py`. The review consumes the pinned independent dispatch certificate; source generation uses actual reachable fragments. The first two commands regenerate this scope's proof/source, so preserve the parent's sealed copies once integrated.

Audit verifies source/certificate/CFG/baseline hashes, all physical bytes and fragment boundaries, zero duplicate or baseline-overlapping storage, the exact71 FUNC entry-fragment sizes, all311 RELA,73 strict UND, actual existing RAM carrier/view types, prior/direct dual-use identities, all ordinary pairs and both LOW-free self-HI anchors. Strict final linking rejects exactly73 UND and yields no complete ELF. Address-witness linking checks every byte at original VA; that ELF is not firmware.

Five actual negative cases per language mode are rejected: dropped control relocation; PCREL store-LOW addend+4; self-PC HI addend+4096; separately assembled/linked standalone missing-callee ABS-FUNC masquerade; actual captured FUNC with only `st_shndx` changed to SHN_ABS, preserving STT_FUNC/type,size,value,body bytes and relocations. Receipt records actual fixture paths/hashes and original/mutated ELF symbols.

Final receipt `build/99a2e61afa46404b93a19bf823c547a2/verification.json`, SHA `ec405a9f737df35a2f603397b724069156323ce74b38c81b6cc10099403681a4`. C/C++ object SHA `da2d37908a7be6178136367ef45ea54f64f48b2982533eb6bb77b16bc7582c62`.

## Sealed inputs

| Sealed integration input | SHA256 |
|---|---|
| `src/direct_expansion_native.c` | `33d8b25588870fb7593d3d697a14a316ff4617d1e5a0b844615bd1a3e659e517` |
| `src/direct_expansion_native.h` | `aa681916e580d3050383e004b7785a890952db3452abaf70d1a50c92384d0340` |
| `plan.json` | `f9a5f82e4980bfb26c2ea8c7da9273094f859bd094564b693805dfeec5eedc4e` |
| `cfg-proof.json` | `7426eb0c195c7f855997df6b07348ba4d0e189cfc92c5a7c10bbdbead1d27265` |

Plan schema `ID2966-all71-direct-fragment-native-plan-v1`; `CFG_review_sha256` equals the above cfg-proof digest. Root handles composite integration. These four inputs are sealed; only this README was written afterward. No prior source or build artifact was overwritten. `source_C_ABI_proved=false`, `target_ready=false`, `ota_verified=false`, `native_BIN=false`.
