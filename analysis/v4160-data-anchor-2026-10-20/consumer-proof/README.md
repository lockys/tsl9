# 1AB58 bounded consumer and typed data-anchor contract

PASS for current captured evidence. This folder supplies an offline machine contract, not a native provider or a generic-validator change. The original base symbol remains UND in the audited baseline. No byte at1AB58 is captured or allocated here.

The source is the original ID2966 image SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, base8000. The baseline receipt is `experiments/tsl9-v4160-startup/build/table-extension-c0d5de329b174882b7261bdce816e4ab/verification.json`, SHA256 `d4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8`. C11/C++17 actual objects both hash to `cee66d13661baa0868a472e4c8f608cf521143abb03ae72e2725bdd0c0d36772`:549 allocated sections,6302 RELA,61 genuine UND. The checker reopens both actual objects, verifies all captured code bytes against the source and validates the integration-spec hash against that receipt.

## Exact represented use

Every actual relocation is normalized as S+A. There is exactly one canonical or same-numeric reference to1AB58: F9FA HI20 type23 to `__tsl9v4160_address_1ab58`, addend0. F9FE LOW12_I type24 refers to the same section's own F9FA local anchor, addend0. Actual symbols, section indices, offsets, types, raw words and complete records are retained in `contract.json`; no other represented materialization to the base was found.

| PC | Original operation | Proven consequence |
|---|---|---|
| F9EC/F9F0 | form GP+84, load pointer | numeric pointer slot20004054; contents/lifetime remain unknown |
| F9F2 | LBU a4,0(a5) | sampled value is unsigned8 |
| F9F6 | ANDI a4,7 | index0..7, independent of sampled pointer-content lifetime |
| F9F8 | BEQZ a4,FA22 | zero index does not reach table read |
| F9FA/F9FE | AUIPC/ADDI a3 | exact numeric base1AB58 |
| FA02 | ADD a4,a3 | base+index; scale1 |
| FA04 | LBU a5,0(a4) | exactly one byte at offsets1..7 |

The complete56B local CFG, raw/r2 instruction checks and computed dominators prove that the normalizer, mask, nonzero guard and address formation dominate FA04. Exhaustive finite bitvector arithmetic after those raw checks produces offsets1..7. Byte0 and offset8 are rejected; no eight-byte object is inferred. Static negative fixtures additionally change the mask, invert the guard, widen/offset the load, or introduce a known guard-bypass edge and are rejected. This is host-only static analysis, not an instruction executor or emulator.

## Current known ingress and last uses

The checker scans original direct-control instructions throughout all549 captured allocations and every6302 represented relocation in each actual language object. The only external control reference into the local consumer is D022 JAL→F9EC. Own LOW anchors and internal branch records are retained separately, rather than treated as external entrances. No external linear fallthrough or known guard-bypass target was found. All534 relative-table expressions are checked against their actual same-site ADD32/SUB32 records and original target/base arithmetic. The two self-PC dispatch sites8556/85B6 contribute31 finite dispatch edges plus one linked local RET continuation; none bypasses this guard.

Forming a base address is not enough to prove that only seven bytes can be consumed. The proof therefore checks both known paths carrying the live a3 base and a4 effective pointer beyond FA04:

- FA1E tails to actual provider13D48. Its first call13D4C→135E6 reaches original LUI a4 at135E6 and AUIPC a3 at135E8 before any dereference of these values or another call. Both pointer registers are overwritten by those instructions.
- FA22 returns to the sole represented caller D022. Continuation D026..D02A restores stack state, then D02C tails to13C4E. Original LUI a4 at13C4E and AUIPC a3 at13C50 overwrite the pointer registers before a use or another call.

These checks use actual section-backed providers and their source bytes; a guessed C calling convention or generic caller-clobber assumption is not substituted. No known path passes a live base into an unbounded callee that may read byte0. This does not exclude arbitrary dynamic callers, unrepresented raw-image references, register aliases, interrupts, corrupted contexts, runtime code changes or opaque memory side effects.

## Exact prospective data-anchor model

The baseline's `.rodata.tsl9v4160.readonly_view_1ab50` is an actual PROGBITS section, flags2, size8, with original bytes hash `c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770`. Its real GLOBAL OBJECT is size8/value0 in that section. The existing1AB50 NOTYPE0 view and actual section identity are also checked.

`data_anchor_contract` requires a distinct `existing_data_anchor` role: original canonical1AB58 must become GLOBAL NOTYPE,size0, section-relative offset8 in that exact old carrier. It may not be ABS, an existing-code view, a different same-numeric section, or a new object/storage allocation. This is the one-past address of an observed carrier; it does not prove an original C same-object relationship.

The separate observed fragment is `[1AB59,1AB60)`, seven bytes `334c667f99b2cc`, SHA256 `98f23e6f512b89f9be02a70581aff579a76ac9d9422e2ec397319e9ea096b185`. A future provider must use an exact read-only OBJECT7 carrier with those original bytes and no overlap. Current549 storage covers neither this fragment nor gap `[1AB58,1AB59)`. The gap remains unallocated; byte0 is not padded or inferred. This folder only describes the typed contract and does not implement that future provider.

The separately sealed synthetic probe (`report.json` SHA `9fed57a52af241d7c9bab3af39de91b4f7d6062670984958511845f0e402d38b`, seal SHA `36888f067a7b78510b65a6bc38e70a6f6dee0368b32f31205f797eaea22cb20a`) proves LLVM ELF representation only. It explicitly found a LOAD segment and a zero file-padding byte over its unallocated-section gap. Thus no physically unmapped/absent-byte claim follows from this design.

## Replay and limits

From the retained W snapshot:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/prove-consumer.py
```

The command reads retained actual files, AST-extracts only named functions from hash-pinned ELF/raw helpers, invokes local r2 for disassembly and writes only `contract.json` in this folder. Historical absolute paths are replay dependencies. It does not import producer entry points, build or execute target code, access the network, generate a provider, alter ROOT/D or change old seals. No byte0, arbitrary alias closure, original ABI, physical memory, full firmware, BIN, hardware or OTA readiness is claimed. `seal.json` records the frozen members after read-only verification; further changes belong in a new scope.
