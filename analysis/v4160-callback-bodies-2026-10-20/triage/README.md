# ID2966 callback bodies: sealed raw/r2 triage

Baseline fbae5cf1888447b5b1efbf9f1554c67c receipt SHA683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee; actual547alloc/6258RELA/63UND (resident ROM direct1 plus62 materialized-only). Original ID2966 V4.1.60 image SHA0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667, model base8000. Offline only, no RV32 execution/emulation, network, hardware, flash or BIN.

| Original address identity | Captured range | Bytes/instructions | Actual materialization PCs |
|---|---|---:|---|
|__tsl9v4160_address_f4d0 NOTYPE0|F4D0..F578|168B/54|F68C,F6BE|
|__tsl9v4160_address_f578 NOTYPE0|F578..F630|184B/61|F6F0,F722|

Both original names must remain NOTYPE,size0; a subsequent component supplies separately named captured_body FUNC helpers in the same physical sections/addresses. Total352B/115instructions in2 contiguous new captures, no local holes/shared bytes/old547 overlap, no unclosed boundary/budget/decode/r2 mismatch, no indirect/finite/literal candidate. Full in-image raw CFG successors are followed until terminal or real known storage/root boundaries; no4K distance rule or first-RET span truncation is used. Both observed graphs reach their own RET, so no inter-section fallthrough adjacency contract is needed.

Both C/C++ actual6258RELA collections are normalized as S+A and scanned for references anywhere in the352B intervals. Exactly the four HI20 materializations above are found; each original AUIPC+ADDI forms a5 and references the original NOTYPE UND name. All relocation types are scanned, not just prefix/direct labels. The full scan count/type histogram/digest and selected4rows are retained; normalized C/C++ multisets match. Arbitrary runtime-indirect or unrepresented raw-image ingress remains unknown.

Independent materialized-review/review.json SHAe3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d supplies four current caller chains into F47E, the selected F498 C.JALR a5 consumer with RA F49A, guards, actual incoming scan and static counterfixtures. It independently rechecks these352 original body bytes. This proves specific codepointer uses, not all incominga5 values or C/IRQ ABI. The native component should pin this certificate separately without changing this triage.

Six direct calls have only three current real parent providers (two sites each):82A8 size42,9124 size300,F1C2 size594. Their actual GLOBAL FUNC symbols are section-resident,type2,section value0 and cover those true sections; original bytes/flags/full RELA counts4/15/78 are retained in relationships.required_existing_code_storage. Old bytes/relocations remain in their old modules, never copied or re-emitted. No new unknown code dependency is revealed.

Sixteen normal AUIPC own-LOW pairs include9I/7S. Fourteen target the actual RAM carrier plus offsets; two self-address materializations form the original callback identities (F4F2→F4D0,F5B2→F578), passed toward9124. Original NOTYPE roles are retained even for self references. No RAM/view/data extent or runtime value is supplied. Numeric RAM addresses and stack operations do not prove physical RAM/stack validity or original calling convention.

Recompute only here, offline: python triage-callbacks.py; python analyze-callbacks.py. The latter independently reopens actual C/C++objects, raw graph edges/calls/bytes, own-LOW formats/targets, physical partition and complete three provider contracts. This triage generated no native source. The future352B module can have2FUNC+2NOTYPE and4standalone UND (three existing parent code providers and true RAM), preserving every prior materialized/ROM/dynamic/IRQ obligation.
