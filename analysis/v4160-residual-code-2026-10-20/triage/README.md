# ID2966 residual direct-code triage

Fixed image ID2966 V4.1.60, model base8000, source SHA0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667. Baseline receipt e1083b45264141229a6826f85a13b0b4 SHA2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c; actual545 allocations/6256RELA/65UND. This folder only inventories static evidence; no native provider or BIN was generated, no target execution/emulation/network/hardware.

| Entry | Captured interval | Bytes/instructions | Actual incoming |
|---|---|---:|---|
|call_9ae4|9AE4..9AF0|12B/4|1557E JAL|
|call_f666|F666..F672|12B/4|B192 JAL|

All6256 actual ELF relocation records in each C/C++ mode were normalized as S+A and scanned for references anywhere within the two12B body ranges, including direct control, PCREL, absolute and paired relative-table records. Exactly these two incoming references were found; both original encoded JAL targets match. C/C++ normalized relocation multisets match. This does not prove the absence of arbitrary runtime-indirect or unrepresented raw-image references.

Both local graphs contain three linear instructions followed by RET, no calls/branches/tails/indirect/holes/shared bytes/old545 overlap or budget/4K cutoff. All8 raw instruction widths/bytes/flow edges match the independent r2 disassembly. Complete reachable captured view is24B in2 physical fragments; no first-RET truncation or source-language function-extent assumption is used. Unknown C ABI remains separate.

9AE4 statically decodes LUIa5=40011000, LIa4=2, SWa4,-2028(a5),RET. The numeric store operand is40010814,width4,value2; peripheral identity, runtime effect and physical register contract are unproved. F666 statically decodes LIa5=1,AUIPCa4 and SB own-LOW_S,RET: target2000BF99 equals true existing RAM carrier20004000+7F99. There is one normal PCREL pair; a future component must use real HI20+LOW12_S relocation, retain true__ram OBJECT35160 reference role, allocate no RAM/view and never substitute ABS data. These are instruction-field calculations, not target execution or emulation.

There are no newly revealed direct callees, outward tails, indirect sites, literal or finite-table candidates. If both real bodies are subsequently compiled and integrated with the existing actual RAM provider, the actual direct-UND frontier would reduce from these2+ROM to resident ROM alone. This is conditional static dependency evidence, not verified integration:62 materialized-only UND, dynamic pointers, IRQ/C ABI,1AAE8 missing744B and hardware/OTA conditions remain open.

Recompute offline: python triage-next.py; python analyze-relationships.py; python audit-residual.py. Recompute only within this new folder. Source scripts, original instruction hashes, exact incoming relocation records and static operand fields are machine-readable in triage.json/relationships.json/validation.json. This triage is sealed separately from any later native implementation and the already prepared direct-frontier delivery.
