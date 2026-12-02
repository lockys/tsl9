# Independent post-table-code integration artifact review

PASS with no blocking findings. This scope uses its own stdlib ELF32/raw-control parser and finite host arithmetic against actual artifacts and admitted original bytes. It does not execute/import producers, compile/link anything, run/emulate RV32, access network/hardware, or modify ROOT/native/D/older seals.

Authoritative receipt: `experiments/tsl9-v4160-startup/build/table-extension-2767800224b5423e908e515501c1a862/verification.json`, SHA256 `86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d`.

The sole 76800B ID2966 carrier has SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Model base `8000` is retained static analysis evidence, not physical hardware attestation.

## Actual comparisons

- All 226 prior allocated sections retain size/type/flags/data; 335 allocated global symbols and the full multiset of 871 local views are preserved. All 1559 prior semantic RELA records remain; the exact Counter difference is the declared 1615 records. Old22 relative expressions and the real-section `12B7A` NOTYPE,size0 view remain unchanged. Frozen verifiers and the seven old module inputs retain their hashes.
- Current actual counts are 34146 code bytes plus803 RO bytes, 34949 file-backed bytes in314 sections, plus the original35160B NOBITS RAM:315 nonempty allocations. There are3174 RELA,281 composite module providers and one separately counted old-code view;27 RAM address views remain unchanged.
- The new70 primary entries and49 finite-target graph views partition4283 original instructions/13446B into85 code fragments. The extra case graphs include three already-known entries with zero duplicate capture. Seven necessary case ranges contribute978B/293 instructions;89 new physical sections include those85 code fragments plus four finite RO carriers. Shared bytes are allocated once; neither root-local holes nor another root's captured bytes become implicit zero-filled storage. Every local raw successor/call continuation and selected outgoing edge is checked. Callee return is a stated continuation premise, not an ABI proof.
- All69 prior ordinary direct UND identities are admitted, plus the original1069E identity. Its two prior materializations and three new direct sites `A062/B03E/B064` retain the same address identity. `__tsl9v4160_address_1069e` remains NOTYPE,size0 alongside its actual34B captured FUNC helper; the call `106A8->ED00` remains UND. All70 FUNC sizes mean entry-to-physical-fragment-end, not original complete functions/C prototypes.
- `C19C` is a local NOTYPE,size0 instruction label at offset8 of the actual C194 section, with original instruction bytes. The branch uses that true local provider, not another section's FUNC or an ABS numeric shortcut. Five actual cross-section linear fallthroughs retain original-VA adjacency; arbitrary layout safety is not claimed.
- Four new unsigned guard/table domains are independently checked from original opcode/register/immediate fields:72/44/44/96B, indices0..17/0..10/0..10/0..23. All256 possible loaded-byte values are handled by finite host arithmetic.64 raw words yield49 unique even instruction targets, all in actual captured code. These are normal local guard-fallthrough domains under original table bytes; arbitrary external entries or corrupted state are outside the proof.
- All86 relative32 expressions (old22+new64) have actual zero initial words, exactly one ADD32 and one SUB32 at each site, real code/base operands and explicit addends. The complete same-site list/Counter is preserved. `(initial + sum ADD(S+A) - sum SUB(S+A)) mod2^32` equals each original word. Actual linked witnesses reproduce every original allocated code/RO byte. Original encoded deltas are not also copied as initial words.
- Raw references account for945 new direct controls and271 normal AUIPC/own-LOW pairs, including77 S-format LOWs. All217 nonzero HI addends use the true old RAM carrier;184 GP-relative sites identify73 numeric addresses inside that carrier. These address references do not provide runtime values, original data types or ABI guarantees.
- Actual transfer counts are167 indirect calls,46 nonreturn tails and240 RA returns. Nine captured finite domains comprise prior8520 two, prior table-cases three and four new tables. The five new ROM4004C pointer-load sites and input callback10846 remain separately unresolved; the slot address does not prove its target, read/write extent or ABI. Other prior dynamic obligations remain.
- Actual UND use classes are66 ordinary direct-only,49 materialized-only and ROM40000:116 symbols/116 distinct addresses, no mixed roles. Strict linking fails only for those missing names and leaves no strict ELF. Numeric witness bindings provide addresses, not missing implementations.
- C11/C++17 merged object hashes both equal `4ce1796cef520fb8c94b62e078ae3538a58745200cde038037a35f679a8051b4`; witnesses both equal `1e4cf2265fbb3cc9d6f13e63b726a2c72e7310234a797a226902c201f95273f2`. Standalone C/C++ artifacts also match independently.
- All17 real standalone counterfixtures per language fail this independent inspector. Captured-FUNC-ABS changes only `st_shndx`; five typed-view fixtures change only `st_type`, including1069E. Missing-callee ABS adds no body. A real four-record cancelling ADD/SUB pair retains every initial and final allocated byte but fails exact Counter multiplicity. Raw-delta/nonzero initial, dropped/changed controls/LOW/SUB/addends and extra unproved storage are rejected. Actual composite relative32 and old-code-view ABS fixtures are also read and checked. The composite generic selected-ABS fixture remains a NOTYPE-view example, not its own new-FUNC mutation claim.

Seven final delivery documents were read and pinned in `reviewed_document_hashes`; their supplied hashes match actual files. The final report records actual input hashes and all role/reference/algebra/CFG ledgers.

## Read-only replay

The retained original workspace and historical artifacts are required. An explicit `--workspace` permits running this checker from a copied review folder against that fixed original workspace; it does not search for substitute inputs. Nothing below runs a producer or target.

```powershell
$w = 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea'
python -X utf8 -B "$w/apk-analysis/tsl9-v4160-post-table-code-2026-10-20/integration-review/inspect.py" `
  --workspace $w `
  --receipt "$w/experiments/tsl9-v4160-startup/build/table-extension-2767800224b5423e908e515501c1a862/verification.json" `
  --document experiments/tsl9-v4160-startup/README.md `
  --document experiments/tsl9-v4160-startup/POST-TABLE-CODE.md `
  --document apk-analysis/tsl9-v4160-post-table-code-2026-10-20/README.md `
  --document apk-analysis/tsl9-v4160-post-table-code-2026-10-20/REPLAY-NOTES.md `
  --document apk-analysis/tsl9-v4160-post-table-code-2026-10-20/NEXT-WORK.md `
  --document apk-analysis/tsl9-v4160-post-table-code-2026-10-20/native/README.md `
  --document apk-analysis/tsl9-v4160-post-table-code-2026-10-20/indirect-review/README.md
```

Read-only replay requires byte-exact report equality and checks all three sealed members. `--write` is rejected once sealed. Hardware identity, ROM/BOOT/IRQ/stack/physical memory, full required functionality, all indirect ABI/contracts and original BLE OTA acceptance remain unproved. No reconstructed runnable/flashable BIN is supplied; target/OTA/native-BIN gates stay false. Reviewer writes stop after sealing and a successful read-only replay.
