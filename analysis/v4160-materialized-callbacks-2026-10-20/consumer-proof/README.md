# Remaining materialized consumers and conditional callable values

PASS within this offline static scope. The authoritative baseline is `experiments/tsl9-v4160-startup/build/data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6/verification.json`, SHA256 `7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc`. Its actual C11/C++17 object SHA256 is `409b69ab4d09c6a2a8d91c73305b60a72215ae4a99d85fe600dd4359c57f8e9c`:550 allocated sections,6302 RELA,60 UND comprising59 materialized-only names plus resident ROM. This folder does not integrate or build new providers.

`raw-ledger.json` freshly inventories all59 actual names and93 HI20/own-LOW pairs. Every source PC, target, register, original pair, anchor, section, relocation record and bounded context is retained;94 r2 contexts include the separate ROM reference. Actual C/C++ objects, source image SHA and original raw fields are checked. Targets are classified from their consumers, rather than address order, symbol prefix or apparent code bytes. The fixed source is ID2966 SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, base8000.

## Classification of all59

| Proven bounded role | Count | Scope |
|---|---:|---|
| Conditional callable value |35|Specific register-preserved path to an indirect call, directly or through a registration slot|
| Direct data read, extent open |5|Indexed LBU/LW/LHU address use; no complete object or lifetime bound|
| Conditional data pointer, lifetime open |3|Pointer stored in mutable RAM and later reloaded for data reads|
| Unknown parameter or stored field |16|Opaque ROM/indirect-call parameters or record fields without a proved instruction-call-target consumer|

The35 callable seeds are:

```text
99E8 9F74 A2EA A3CC A4CC A4D8 AAD8 AAE2 AAF2 B29A B5F6 D50A
D7A4 D7B0 D7BC D7C8 E0BA EE30 EEE0 F468 FB1E FB5E FD3E
1056E 1059C 105C4 105D0 105EC 10630 106E0 107C0
1333C 176A0 17CF4 181A0
```

`seeds.json` gives each exact materialization and the statically decoded instruction path that preserves the value through its consumer. The5 addresses1056E/1059C/105C4/105D0/105EC reach1083C in a0;1083E moves it into a5 and10846 executes C.JALR a5. Their alternate a3 paths reach107C6, which executes107D6 C.JALR a3. Other paths reach9124, directly or through conditional forwarders: D8E2 preserves a0, D90E forwards a1 atD93C, and AB08 forwards a4 atAB54 on its zero-a2 branch.

This registration interpretation is supported by original dataflow.9124 stores incoming a0 at RAM2000BE08+12*i+4 on its free-slot creation paths, at9166 or921C. In the original901A selected-slot routine,9040 loads the same field into a3;9042 checks nonzero and9058 executes C.JALR a3. The original901A bytes are evidence of that consumer, while its canonical address remains an opaque parameter/UND in the audited baseline. No claim that ROM actually enters901A, that every registration succeeds or that arbitrary slot writers are closed is made. Slot availability, selection, unchanged stored value and ordinary entry are conditions of this specific value-to-call path. This does not establish a C ABI, source-language function extent or physical execution. Each original canonical NOTYPE0 identity must remain separate from any later captured FUNC helper.

The data-read-only group is19ED8/1A018/1A078/1AAE8/1AB48. The mutable-pointer group is1A430/1A454/1A478. Its branch-specific setter limits remain17/17/53; freshly loaded pointer/limit/counter state has no global writer, alias or IRQ invariant. D7A4/D7B0/D7BC/D7C8 now have conditional registration consumers and therefore belong to the callable group; no12B object is inferred from spacing. The16 unresolved values, including901A,1979A/197BE/197F0 and several ROM parameters, remain unknown. Their stored-field or argument uses do not by themselves establish callback ABI. In particular18F56 only writes six destination bytes; the later configuration record reaches an opaque ROM400A4 slot, whose field semantics are not proved here.

## New10630 body: a274B read domain, not a34B object

1A4F4 was not one of the old59 UND. It is a new materialization exposed by the newly selected10630 body. `literal-proof.json` checks original fields, the complete110B local body, normal-entry control and current known ingress.10648 turns an unsigned byte into boolean0/1,1064E multiplies by17, and1066E reads byte offset0 or17.10676 then freshly loads an unsigned byte counter at numeric20004148;1067C reads offset17*boolean+counter+1. The union is offsets0..273,274B at[1A4F4,1A606).

The AND15/writeback at10686 occurs after the read. It cannot justify a first-sample counter bound of15. The proof retains all256 counter values, including boolean1/counter255 reading offset273 before the subsequent writeback becomes0. The byte reads are before any direct call;1067C overwrites the base/effective pointer register with the loaded byte. No live base is passed to the subsequent12A08 call. This local read bound requires no lifetime assumption about the counter. Arbitrary mid-body entry, corrupted context, runtime code mutation and global aliases remain outside the claim.

Actual old550 storage overlaps45B of this domain, so a single new OBJECT274 would duplicate old storage. The exact partition is:

| Original interval, end exclusive | Bytes | Required handling |
|---|---:|---|
|1A4F4..1A518|36|New observed RO fragment; canonical NOTYPE0 at its start, separate OBJECT36|
|1A518..1A527|15|Reuse the exact existing carrier and providers|
|1A527..1A528|1|New observed read byte|
|1A528..1A537|15|Reuse the exact existing carrier and providers|
|1A537..1A538|1|New observed read byte|
|1A538..1A547|15|Reuse the exact existing carrier and providers|
|1A547..1A606|191|New observed RO fragment|

The seven intervals cover exactly274B once: new36+1+1+191=229B plus old45B. The one-byte fragments are possible original reads under the conservative U8 domain, not padding. `new_fragments` records exact source bytes and hashes; `required_existing_readonly_storage` records actual old OBJECTs, section identity/type/flags/size/bytes. These are observed fragments, not original C whole-object types. Source bytes exist throughout the domain and address arithmetic does not wrap.

## New-code preservation check

`review.json` independently re-decodes the producer's frozen35 seeds plus8 necessary direct followups:2658B,44 fragments,865 instructions,188 direct controls and91 normal AUIPC pairs. It checks every original byte, width, flow edge, pair target and low format. No new indirect transfer or additional finite dispatch is present; the only new unresolved materialization was1A4F4. Existing FD6A storage is referenced through its prior code view rather than duplicated.

No new external interior control, linear fallthrough or interior materialization bypasses either the retained F9EC/1AB58 consumer or the new10630 read normalizers. No new materialization targets1AB50..1AB60. The older534 relative expressions and two self-PC dispatch domains retain their obligations; new code contributes no relative table. These are bounds on inspected code. RAM/stack-based pointers may still alias unknown memory, so the negative canonical-reference scan is not a global proof that byte0 can never be read.

The existing1AB58 typed one-past anchor, separate7B read carrier, unallocated byte0 section gap and last-use/ingress conditions must remain unchanged. No new data is captured at byte0.1AAE8's first-index lifecycle, aliases and missing744B remain open. ROM, dynamic targets, IRQ/C ABI, physical memory, hardware and OTA are not established by these host checks.

## Replay and frozen outputs

Using the existing host Python in the original W snapshot:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/inspect-materialized.py
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/prove-seeds.py
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/prove-literal.py
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/review-consumers.py
```

Scripts only read retained artifacts and original raw data, invoke local r2 disassembly and write this consumer-proof folder. Static register liveness and finite bitvector formulas are not a CPU stepper. Raw/seed/literal mutation fixtures reject changed call registers, slot store, load width, scale and counter-read semantics. Historical source/report/helper paths and their hashes are retained replay dependencies. No ROOT/D/old seal/generic edit, target execution, emulation, network, hardware, flash, native provider or BIN operation occurs here. `seal.json` freezes the members after read-only verification; further work belongs in a new scope.
