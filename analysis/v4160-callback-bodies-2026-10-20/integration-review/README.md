# Independent callback-bodies artifact review

PASS in the bounded offline scope; no blocking findings. This reviewer parsed actual C11/C++17 ELF files, original bytes, symbols and RELA lists without running a producer, compiler, target, emulator, network or hardware operation. review.json uses flat receipt and receipt_sha256 fields and pins all eight frozen documents.

The prior547 allocations retain exact bytes/type/flags,669 allocated globals and the full3466 local-symbol multiset including unnamed SECTION symbols. All6258 semantic RELA remain, plus exactly44 new records. Current:549 nonempty allocations (548 file-backed plus35160B NOBITS),53250B code,3008B RO,6302 RELA,673 globals and3491 locals (2941 named plus550 unnamed SECTION symbols). The534 relative expressions,27 RAM views,2 old code views and6 fixed-layout contracts remain unchanged. C/C++ objects and numeric witnesses are byte-identical.

New352B/115instructions: F4D0..F578 (168B) andF578..F630 (184B), two complete captured local CFGs. Original canonical identities remain NOTYPE,size0 with separate true FUNC helpers sharing physical storage once. All12 controls and16 AUIPC/own-LOW pairs are independently decoded. Six calls target true old82A8/9124/F1C2 providers, twice each, preserving complete42/300/594B and4/15/78 RELA in old modules. Fourteen pairs reference the existing RAM carrier; two form original callback addresses. No new RO/RAM/table/unknown indirect dependency is invented.

Current known direct/computed ingress is rescanned: new external edges target only those three normal entries; all other new edges stay in the new CFGs. No declared relative-table target bypasses F47E guards. Four wrappers form a5 and preserve it toF47E; only entry_a2!=0 and entry_a4==0 reaches F498 C.JALR a5. The a2-zero path reloads saved a5 afterF1C2 and passes it to90B0 as a key. This is conditional source evidence, not arbitrary callback-domain, memory-side-effect or ABI closure.

All12 actual standalone negative fixtures per language are independently reopened and rejected, including captured-FUNC SHN_ABS, two original-view type-only promotions, missing callee/RAM ABS and extra storage. ROOT actual ABS-provider/code-view and relative32 countercases are independently rejected. Strict links fail for exactly recorded UND identities and leave no strict ELF. Current61 named UND/61 addresses =60 materialized-only plus direct ROM1. Raw counts:178 indirect calls,56 non-return tails,440 returns. All16 finite domains remain (14 relative consumers plus2 self-PC sites).

The structured documented_corrections retain per-pointer17/17/53 with raw PCs. Pointer stores resolve to numeric2000BF88; shared halfword limit store to2000BF86. This corrects an old interpretation without changing old seals or constructing34/106B objects. Lifetime/alias/IRQ ordering remain unknown. 1AB58 remains UND; the separate synthetic anchor proposal is outside this artifact.

Read-only byte-exact replay from original workspace:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/integration-review/audit_current.py --check
```

For a copied evidence directory:

```powershell
python -X utf8 -B C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-callback-bodies-2026-10-20/integration-review/audit_current.py --check --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea
```

audit_current.py imports only sealed local pure-parser helper inspect.py; both are seal members. --check reconstructs review.json byte-for-byte and verifies every sealed member without writing. --write refuses a sealed folder. baseline-contract.json remains historical preparation, not final verdict. Historical ROOT README preimages are explicit; no old sealed report or D file was edited.

Numeric witnesses are not firmware. target_ready/native_BIN/ota_verified and target execution/emulation/network/hardware gates remain false. Physical MCU/PCB/RAM/stack/IRQ, ROM, remaining pointers and OTA acceptance remain unproved. No flashable reconstructed BIN exists.
