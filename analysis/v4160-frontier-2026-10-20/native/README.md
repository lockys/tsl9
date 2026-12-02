# ID2966 priority ten native component

762 B / 10 code sections / 10 FUNC symbols / 33 semantic relocations / 10 strict UND. C11 and C++17 compile to identical RV32 objects. Every original byte is preserved before relocation and at the original VA after numeric address-witness linking. This component provides captured instruction bodies, with no inferred source prototypes or C ABI. No target execution/emulation, network, hardware, final BIN, experiment/D/publish-repository changes occurred.

## Source and CFG proof

Source: fixed exported `ID-2966-V4.1.60-decoded.bin`, 76800 B, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, model base 8000.

`cfg-proof.json` contains only the ten selected graphs plus their original-bit instruction evidence. A fresh raw-bit CFG and read-only r2 run matches the sealed inventory digest `90d0811af197fb1ecacbd830bd03cee48a09e8ebaa4139536c763e7ac6274583`. Each body has zero holes, no unsupported instructions, no local-domain external branch, no budget cutoff, and no overlap with the other nine captures or the baseline's 53 allocations. The original inventory scope was read-only and remains unchanged. Calls are recorded without recursively capturing callees; assumed return continuation only bounds the caller and does not prove the unknown callee's behavior or ABI.

All entry names are `__tsl9v4160_call_<lowercase hex>`, ELF global FUNC in their own actual code sections:

| Symbol suffix | Original extent (end excluded) | Bytes | SHA256 |
|---|---|---:|---|
| `18E1C` | `18E1C..18E86` | 106 | `4dd9cb3ccc089fb8cb3a8ef58ba71457f7290d57cf334d773f778c0795305f9a` |
| `1904A` | `1904A..19076` | 44 | `4ce3bc9471c59cb7a2923e309a778c34a5188cbd3d5f998f66a779801a387773` |
| `19124` | `19124..19142` | 30 | `ca3d4aef350f5c783ee6eeae7d25ba85b74055551058135024d07edf1804e864` |
| `19142` | `19142..19160` | 30 | `e74e208ea699962ecf8c71269627881ab8edfd64787710b410c6c74a3607d6d5` |
| `19160` | `19160..1917E` | 30 | `a5541a42d8ec2844fcd1d2df5492c90e2b140ce22ae79b02f50e330277c31b60` |
| `1917E` | `1917E..1919C` | 30 | `bec2619b2d742c8bfa1b82087f6cea1ed8a133adb89b25258a487ef2e2d2648e` |
| `196C4` | `196C4..1971E` | 90 | `8574d8ab692cc6059b292497b0a55382da3253274be2d177373198ccf02f1c0a` |
| `1971E` | `1971E..1973C` | 30 | `148a4818cde77e655c5184a6db58463b502dffe522a29ad55c1f6e2d0dd05fe7` |
| `199E2` | `199E2..19B16` | 308 | `c4adfa47a73e8a89af8c8625961cd798292c7c478503a250a005f885bc3e64a0` |
| `19B16` | `19B16..19B56` | 64 | `db9229526342b615e61627737672782a6620c99170d608bb956f9d10356884ab` |

## Relocations and unresolved providers

33 RELA: JAL2, RVC_JUMP5, BRANCH3, RVC_BRANCH9, PCREL_HI20×7 and PCREL_LO12_I×7. Each PCREL low relocation uses its own high instruction anchor. All direct branches, compressed control transfers, direct calls, AUIPC materialized addresses and low operands are audited against original instructions. No RELAX or ABS provider is accepted in the standalone component.

| UND | Original numeric address | Role |
|---|---|---|
| `__tsl9v4160_address_1979a` | `1979A` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_197b8` | `197B8` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_197be` | `197BE` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_197f0` | `197F0` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_1995c` | `1995C` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_1ab1c` | `1AB1C` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_call_18f56` | `18F56` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_19106` | `19106` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_19b56` | `19B56` | unimplemented_direct_code_entry |
| `__tsl9v4160_data_2000418c` | `2000418C` | data_address_only_reference_no_storage_or_value_provider |

Six new FLASH materialized addresses remain opaque UND. Their values do not supply a code body, constant data extent, original type, or descriptor semantics. The three direct callees remain UND; this component does not expand their closure. New RAM418C is address-only and allocates no storage. It may be bound by the parent to the existing real RAM carrier using a zero-size section-relative view, without claiming its value. There were no old real providers at these ten referenced addresses to duplicate or rename.

GP-relative sites are `199EC: SW a5,384(gp)` (numeric20004180) and `19B30: ADDI s0,gp,388` (numeric20004184), requiring GP20004000. Values passed to or produced by opaque resident operations remain unknown. Observed argument lengths do not establish a callee's read/write extent.

## Four indirect calls and one indirect tail

The graph/plan records these as distinct transfer kinds. The listed numeric table-slot calculations describe original instructions and their local base constants, not supplied ROM function bodies. Where a base register survives a prior opaque call, its actual preservation is an unproved runtime/ABI condition.

| Site | Transfer | Original pointer load | Original local argument evidence |
|---|---|---|---|
| 19A04 | C.JALR a5, link19A06 | 199F4 LW a5,60(s0), original local LUI s0=40000 → slot4003C | a0 from slot40034; a1 materialized1AB1C; a2 literal21 |
| 19A38 | C.JALR a5, link19A3A | 19A34 LW a5,72(s0), conditional preserved s0=40000 → slot40048 | a0=sp+16; a1=0; a2=64 |
| 19AEC | C.JALR a5, link19AEE | 19AE2 LUI a5=40000; 19AE6 LW a5,164(a5) → slot400A4 | a0=sp+16; other live argument values unknown |
| 19B2E | C.JALR a5, link19B30 | 19B1A LUI s1=40000; 19B1E LW a5,128(s1) → slot40080 | a0 materialized1995C |
| 19B54 | **C.JR t1 indirect tail**, no new link | 19B40 LW t1,88(s1), conditional preserved s1=40000 → slot40058 | a0 loaded via GP+388; a1=2000; a2=2EE00; frame restored, original RA retained |

These are five unknown pointer transfer sites, not five returning calls. `19B54` is not replaced with a RET or guessed callable wrapper. All actual pointer values, target bodies, register effects, source ABI and resident operation semantics remain unproved. Prior pointer obligations are preserved. The exact instruction context is retained in plan.dynamic_pointer_obligations, explicitly marked as context rather than a complete path-sensitive value proof.

## Verification and negative evidence

Host-only reproduction: `python review-priority.py`, `python generate-frontier.py`, `python audit-frontier.py`. The first two deterministically regenerate files inside this new native scope. Once used by the parent, preserve its pinned copies. No host script executes RV32 instructions.

Audit verifies the fixed source hash, CFG hash, baseline receipt digest, zero holes/overlap, ten ELF FUNC definitions in actual code sections, all762 bytes, all33 RELA, the exact ten UND, full original instruction relocation coverage, own-anchor LO operands, fixed-VA witness equality, and C11/C++17 object equality. Strict final linking rejects the ten UND and yields no strict complete ELF.

Four actual negative cases are rejected in each language mode: dropped control relocation; PCREL HI addend+4; a missing-callee ABS FUNC masquerade; and an actual captured FUNC whose `st_shndx` is changed to SHN_ABS.

The original missing-callee case separately assembles and relocatably links `__tsl9v4160_call_18f56` as global ELF type2, SHN_ABS/value18F56, size0. It tests a missing callee being replaced by a numeric masquerade; it does **not** replace a captured body.

The new independent case starts with the actual audited native object and changes only the two-byte `st_shndx` field of captured `__tsl9v4160_call_18e1c` to SHN_ABS. Its STT_FUNC type2, size106, original section-relative value0, all body bytes and all relocations remain unchanged. The emitted actual ELF fixture is parsed again to verify every symbol field except `st_shndx` is identical, then handed to the same `inspect()` gate. The gate explicitly requires each captured FUNC's true code section and rejects this fixture. Each mode's receipt preserves the fixture path/hash and original/mutated symbol records.

Numeric bindings used by `ADDRESS-WITNESS-ONLY.elf` are solely byte-comparison fixtures, never implementations or firmware.

Latest audit: `build/b3b40766b43445809e90421ed3c4931b/verification.json`. The four sealed inputs and previous UUID builds are preserved unchanged; this follow-up updates the audit script, README, and latest-verification.json receipt pointer. C/C++ object SHA256 `afe87f173d78c576965027912f7d37bd6c1eda55a53ff5c4c90548fdc6725fdf`.

## Sealed integration inputs

| Sealed file | SHA256 |
|---|---|
| `src/frontier_native.c` | `a69a74dc54b762d7b0b3557b089a3a394c15d68ac249bc2f03a29772fe8dc38f` |
| `src/frontier_native.h` | `4ea3c878ae5b85c3596d3bfef686ca260affd47cb59245f896b307626a3be05b` |
| `plan.json` | `ca22c70a7d5e0e60f50e6963ea0677617d6282bd4ff713059b456e2c4b4bac19` |
| `cfg-proof.json` | `ea8edc1577dded305c5f4453605d89ae8a9c6bde84e49ee88b99781eb1d72ee9` |

The plan's `CFG_review_sha256` equals the above cfg-proof digest. These four inputs are sealed; only this README was written afterward. Root handles the composite integration spec. `target_ready=false`, `ota_verified=false`, `native_BIN=false`; no physical IRQ extent or original C ABI claim.
