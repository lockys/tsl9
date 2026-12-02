# ID2966 actual-ELF 47 direct identities: native continuation

**All47 requested identities captured:4372 B /47 physical code sections /47 FUNC helpers and entries +3 original NOTYPE address views /293 RELA /73 standalone UND at73 distinct numeric addresses.** C11/C++17 objects match, and every byte is identical to the fixed original image before relocation and at original VA after numeric witness linking. No final BIN, target execution, CPU emulation, network or hardware was used. Only this new native folder was written; no experiment, D, publication repository or older sealed scope was modified.

## Root selection and complete bounded triage

Source `ID-2966-V4.1.60-decoded.bin`,76800 B, modelbase8000, SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.

Authoritative actual stage: `experiments/tsl9-v4160-startup/build/extension-630c4e02212949b9b3484eb870ae1b82/verification.json`, SHA `42c6f3383696ed21eae27ef61631d070379ef84f5de811aff783cc2e07da900a`,136 actual allocations. Its real integrated ELF is hash-checked. Root identities are selected from that ELF's **actual undefined direct-control relocations16/17/44/45**, resolved using the pinned current `direct-expansion-integration.json` numeric map; only the resident ROM entry is excluded. This gives44 `call_*` identities plus `address_13346`, `address_17666`, `address_197b8`. No root is omitted because of its name prefix.

Every root received fresh raw-bit CFG and read-only r2 verification over its actual reachable ranges. All47 pass:1526 instructions, holes0, unsupported0, r2 boundary/byte differences0, pre-existing136-allocation overlap0, inter-root/shared reachable byte overlap0. Maximum span is672 B. No root reached the4K forward-domain boundary or40000-instruction hard budget. The triage logic explicitly extends a linear/call-return fallthrough at a domain boundary; an image-end fallthrough or hard cutoff would prevent provider candidacy. No cutoff was silently accepted here. Explicit control edges outside the local domain remain true references, without recursively capturing unknown callees.

`triage.json` retains all original instructions, incoming actual ELF relocation sites, range hashes, terminal/indirect flow, limits and safety gates. `cfg-proof.json` pins that inventory and the136 baseline allocations, actual provider symbols and prior symbol roles. Calls use a continuation assumption for bounded caller inventory, not a proved unknown callee ABI or no-return behavior.

## Physical sections and original symbol identity

All47 captures are continuous, so each has one actual section and no hole filler or shared storage. Ordinary original `call_*` names are FUNC entry-fragment symbols. The three original opaque names remain **global NOTYPE,size0,section-relative**, sharing offset0 with a separate captured-body FUNC:

| Original address view | Type/size | Actual FUNC helper | Body bytes | Original extent (end excluded) |
|---|---|---|---:|---|
| `__tsl9v4160_address_13346` | NOTYPE / 0 | `__tsl9v4160_captured_body_13346` | 672 | `13346..135E6` |
| `__tsl9v4160_address_17666` | NOTYPE / 0 | `__tsl9v4160_captured_body_17666` | 58 | `17666..176A0` |
| `__tsl9v4160_address_197b8` | NOTYPE / 0 | `__tsl9v4160_captured_body_197b8` | 6 | `197B8..197BE` |

The helper's instruction-body type does not redefine the original address identity, recover its C prototype or prove a runtime ABI. Each FUNC size denotes only its actual entry fragment; even a continuous bounded graph may have outgoing control obligations or unknown indirect targets. There are no guessed compiler interrupt attributes or C-callable header prototypes.

Eleven roots have explicit outgoing local-domain edges:

| Root | Explicit local-domain outgoing targets |
|---|---|
| `9792` | `9454` |
| `A204` | `B6EA`, `D05C` |
| `C6A8` | `12A08` |
| `1061C` | `90B0` |
| `1070A` | `90B0` |
| `1074C` | `9124` |
| `10816` | `9124` |
| `12AA0` | `129C4`, `16DAC` |
| `19220` | `191AE` |
| `19248` | `191AE` |
| `197B8` | `1929A` |

Each target is represented by a real existing provider reference or remains a strict UND. Original-name multi-use evidence is retained; a materialized address is not automatically an implemented code/data object.

## Relocations and RAM contract

293 RELA =229 direct/control operands (JAL100,BRANCH59,RVC_JUMP26,RVC_BRANCH44) +32 ordinary AUIPC/LOW pairs (HI32,LO_I22,LO_S10). Every LOW refers to its own high-instruction anchor. There are no self-PC special cases in these47 roots. The audit independently derives the exact required relocation key set and original final target values from source bits.

Seven actual PCREL references use nonzero addends to the real existing `__tsl9v4160_ram` OBJECT at20004000,size35160, representing five distinct RAM targets. There is **no nonzero direct-control addend and no old-code interior target** in this round. The real carrier's role is `existing_actual_RAM_carrier_address_reference`, not a new data-address view. Fourteen existing NOTYPE,size0 RAM views retain `data_address...` roles and actual section-relative provider contracts; metadata does not erase the parent's required views. No new RAM storage or runtime values are supplied. Original GP-relative instructions retain GP20004000; conditional reset initialization does not prove later values.

Standalone external role counts:

| Standalone external role | Count |
|---|---:|
| data_address_only_reference_existing_section_relative_view_no_storage_or_value_provider | 14 |
| existing_actual_RAM_carrier_address_reference | 1 |
| existing_actual_section_relative_provider_reference | 18 |
| opaque_materialized_address_no_extent_or_type_provider | 3 |
| prior_opaque_address_identity_preserved | 1 |
| unprovided_direct_code_entry | 36 |

The73 standalone count includes references to actual existing providers and unimplemented obligations; it is not the final composite unresolved count. Undefined identities are canonicalized by numeric address and actual prior use. All unknown actual pointer targets, resident operation semantics and original ABI remain unknown unless captured evidence says otherwise. Full physical/IRQ/OTA readiness is not claimed.

## Audit and actual negative cases

Host-only reproduction: `python triage-continuation.py`, `python prepare-proof.py`, `python generate-continuation.py`, `python audit-continuation.py`. These regenerate only this scope. Preserve root's pinned copies once integrated.

The audit verifies fixed-source/CFG/baseline hashes; every physical byte; exact section set;50 global symbol identities/types/sizes; all293 RELA; exact73 strict UND; own-anchor LOW relocations; actual RAM carrier/view types; and zero fabricated storage. Strict final link rejects exactly73 UND and produces no complete ELF. Numeric ADDRESS-WITNESS-only linking reproduces every original code byte at its original VA. That witness ELF and its numeric bindings are not firmware or providers.

Eight negative cases are actually emitted and rejected per language mode:

- Removed direct-control relocation.
- Store LOW relocation addend+4.
- An additional real allocated section containing an invented zero byte (unproved hole provider), linked into the object and rejected by the exact section gate. This is a negative fixture, never original gap storage.
- A separately assembled/linked missing-callee ABS-FUNC numeric masquerade.
- An actual captured FUNC with only `st_shndx` changed to SHN_ABS, preserving type,size,value and all section bytes/relocations.
- Three separate actual ELF symbol-table mutations: original address13346,17666,197B8 each changed from NOTYPE to FUNC, while size0,value,binding,section and body bytes remain unchanged. The helper remains FUNC in the same section. Each goes through the same inspection gate and is rejected; original/changed/helper records and actual fixture hashes are saved.

Final receipt: `build/d3d8d9a9a705401aa31dce7c2a1d258e/verification.json`, SHA `16ed3dfaa0d840a5ebaaed189a95bc0c7dcf87093082fe582c876a8513273eed`. Prior receipt817b217eda514533a1226cddf76a8142 remains unchanged and is superseded for fixture metadata: its captured-FUNC record accidentally used the last typed-view fixture path/hash after a loop-variable overwrite. The actual captured-FUNC fixture had been emitted and rejected, but the old record did not identify it correctly. The new audit uses a dedicated captured-fixture variable and reopens every serialized fixture path to verify its hash and actual symbol record. It also verifies byte-for-byte that the captured-FUNC file differs from the native object only at the two st_shndx bytes; all typed-view records are checked separately. C/C++ object SHA `cc2df6c8984a4e5d8b29170fc0b4152f026031aea7003bb29115982c736190af`.

## Sealed integration inputs

| Sealed integration input | SHA256 |
|---|---|
| `src/code_continuation_native.c` | `f84b5bbd24f20c3437905dc38db704262d5772edec6cc8e10c8f1486fa9448bc` |
| `src/code_continuation_native.h` | `ccd1cf63726fe375cb32b33adf02bda5217b7dd3f4f9148e31b03cc862d533e0` |
| `plan.json` | `2cd22ccdece7e04dd213fc3c9a5b5563c59cbc3983fbcf0195ad38f080aa330d` |
| `cfg-proof.json` | `5d010f13cc392e587515daf9ac1b19a511ee993ce21aee375664a29b3b895073` |

Plan schema `ID2966-actual47-code-continuation-native-plan-v1`; `CFG_review_sha256` equals cfg-proof's digest. Root owns composite integration. These four inputs are sealed; this README was written afterward. No prior source/build artifact was overwritten. `target_ready=false`, `ota_verified=false`, `native_BIN=false`; source C ABI remains unproved.
