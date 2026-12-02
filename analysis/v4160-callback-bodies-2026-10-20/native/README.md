# ID2966 two callback-body native components

Fixed original ID2966 V4.1.60 image SHA0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667, model base8000. Baseline fbae5cf1888447b5b1efbf9f1554c67c receipt SHA683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee, actual547alloc/6258RELA/63UND. This folder reconstructs exact original RV32 fragments in C11/C++17 inline assembly with semantic references. It does not infer high-level C functions, callback prototypes, IRQ ABI or runtime semantics. No network, RV32 target execution/emulation, hardware, flash or BIN generation.

| Physical captured code | Bytes/instructions | Original address view | Separate captured body |
|---|---:|---|---|
|F4D0..F578|168B/54|__tsl9v4160_address_f4d0 NOTYPE0|__tsl9v4160_captured_body_f4d0 FUNC168|
|F578..F630|184B/61|__tsl9v4160_address_f578 NOTYPE0|__tsl9v4160_captured_body_f578 FUNC184|

Total352B/115instructions,2code allocations,2actual section-resident FUNC helpers and2original NOTYPE,size0 views. Each pair shares its actual section/address and physical bytes once. Both complete local captured CFGs are contiguous, reach their own RET and have no holes/shared bytes/old547 overlap/unknown indirect/finite table/literal candidate or cross-section fallthrough requirement. Conditional and linear/no-link successors were followed without4K distance cutoff or first-RET span assumptions. Function size means actual captured entry fragment; original C-function/ABI extent remains unproved.

All current C/C++6258RELA records were scanned for references anywhere within these code intervals; exactly four HI20 materializations exist: F68C/F6BE→F4D0,F6F0/F722→F578. They form a5 under the original AUIPC+ADDI bits. The independent hardpinned materialized-review certificate (review SHAe3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d) proves four specific caller paths through F47E to selected F498 C.JALR a5,RA F49A, with guards/ingress checks. Those known paths do not close arbitrary incominga5 values, runtime-indirect ingress, ROM/alias writers or callback ABI. The original canonical symbols remain NOTYPE views even after their bodies are supplied.

Actual44RELA comprise12 direct controls (6JAL,1branch,4compressed branches,1compressed jump) and16AUIPC own-LOW pairs (9I/7S). Fourteen pairs reference the real RAM carrier plus offsets; two self-address materializations atF4F2/F5B2 use the original NOTYPE address identities, not retyped FUNC helpers. Self values are passed toward9124; this raw register-use fact does not establish the callee C prototype or all registration semantics. No relative32 table, RO storage, new RAM or address view is allocated. No GP-relative operand occurs in these bodies; ambient baseline GP/RAM numeric conventions are not proof of physical initialization or memory validity.

All six external calls are to current real parent code providers:82A8(size42,4existingRELA),9124(size300,15existingRELA),F1C2(size594,78existingRELA),two call sites each. required_existing_code_storage binds baseline receipt/object, exact source-byte hash,AX section,GLOBAL FUNC type2,size,section value0 and every old relocation count, plus the true new→old control sites. Their bytes/relocations remain in the original parent modules, never duplicated or re-emitted. The RAM provider remains the actual OBJECT35160B in the original NOBITS carrier at20004000; numerical addresses provide no runtime contents or physical RAM/stack guarantee.

Standalone strict link fails for exactly four genuine UND names:__call_82a8,__call_9124,__call_f1c2,__ram (all with the full __tsl9v4160_ prefix). C11/C++17 object SHA is7b195f8e71a10a58fcc2ebda409bf5c42c635053c6cf7784090463a829e593af in both modes. ADDRESS-WITNESS-ONLY uses numerical bindings solely to verify original linked code bytes; those diagnostic ABS values are not code/RAM providers or a runnable firmware. All readiness gates remain false.

Twelve actual negative ELF fixtures per language mode are rejected by the same inspector: dropped control relocation; control addend; LOW_I own-anchor addend; LOW_S changed to LOW_I; HI addend; a genuine captured FUNC changed only to SHN_ABS; each of the two original NOTYPE views changed only to FUNC while preserving its true body helper/storage; a changed captured code byte; missing-callee ABS masquerade; missing-RAM ABS OBJECT35160 masquerade; and an extra zero-gap allocation. Reported fixture paths/hashes and recorded actual mutated symbols are independently reopened and checked, avoiding metadata-only rejection claims or overwritten fixture variables.

Final audit receipt `C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-v4160-callback-bodies-2026-10-20\native\build\b4494a3ada44425bb61a0071951b11eb\verification.json`, SHA `612b4d073ffd4676070b94c20afd12442db11f46c2d2a3d72d977e7d5e2f3b62`.

If this component is later independently integrated with the real parent providers, these two materialized code-pointer identities can acquire true storage without adding new unknown direct/data/indirect obligations. No integration or whole-program closure is claimed here. Resident ROM, remaining materialized references, arbitrary pointer inputs,1AAE8 first-index/missing744B,1AB58 unobserved base byte, physical MCU/RAM/stack/IRQ and original OTA acceptance conditions remain separate unresolved requirements.

Recompute only in this new native scope, offline: `python prepare-proof.py`; `python generate-callbacks.py`; `python audit-native.py`. Inputs hardpin sealed triage/body relationships, independent current consumer proof and exact baseline evidence. No ROOT,D,publication or prior sealed scope was modified.

Frozen core inputs:

- `src/callback_bodies_native.c` SHA `4dbc0ab9a6caf71649cbeec11c06fcf6a30db1dc418fe1bc25856d838bfe6af8`
- `src/callback_bodies_native.h` SHA `d5b17feb7240a3b7772c6786546c9af07be27433f92549d153b29fa4484442ca`
- `plan.json` SHA `7a956070926e51f0f2156d9a9adaa7a3ee41adde1b5e619448ee5214de849269`
- `cfg-proof.json` SHA `85ac8af58a61656af9f3c02c0db3963c9f759d78504b69da97cb9d96c3a5e48b`
