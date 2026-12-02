# R53 common dispatch control support

Goal remains original-hardware C/C++ firmware accepted by original BLE OTA. R52 is verified progress, not a flashable image. Current authoritative295files/212inputs manifest5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125, verificationec9ef8b790d4942438fb5f1949fedcb9541764c0a056206eb585af26df5a5335, R52delivery804e632cfd7c5288e3f9fbf1f0e59323eebc8a75a012f1942201d557059dd0c7. Prior goal turn classified progress: newnative dispatcher/tables,actualcopy andstaticverification.

## Code scopes

- 8282..8294 (18B), threshold reader.
- 829E..82C8 (42B), original register-level12byte record transfer through ROM slot4004C.
- 10564..10586 (34B), bounded byte counter update.
- 1063C..10642 (6B), actual existing zero-argument tail wrapper to105C8.
- 10642..10692 (80B), original indirect predicate/counter threshold path.
- 10692..106B8 (38B), original delay parameter normalization/multiply and scheduler registration.
- 106B8..106EC (52B), original indirect-call result and scheduler support.
- 107B2..107C0 (14B), original address-carrier wrapper.

Complete spans total284B. Boundaries require full raw/freshr2/canonical agreement, internal controlflow membership andterminal instructions; initial scoped canonical preview is not a completion proof.

Record base2000C1B4 is numeric existingstateBFB4+512; threshold2000BFB0 isstateBFB4-4. Reusing a base does not establish struct/type/extent or allocateRAM. Derive all otherpairs fromraw. ROM4004C remains an address read by originalinstructions, no ROMslot contents read orcompatibilityassertion. New1041A address operand remains opaque,roleunknown,content/body excluded.1051C remains opaque andunchanged.

Sixpublic originalnames829E,10564,10642,10692,106B8,107B2; private8282 and1063C. Existingpublic8202 andhidden9102alias reused withoutcode duplication.105C8 stays honestlyunresolved. No vehicle-frame rewrite implementation added in this scope.

## Evidence and delivery

Read-only candidate capture -> strictunitchecker with RETstubRED inC/C++ -> originalinstructionimplementationGREEN -> add23rdnativecomponent andupdate exactABI/reloc oracle -> independentlycrosscheck oldnativebody/component/RO/vector preservation -> scopedproductcopy tofixedre-tsl9 -> actual5run integrity+unit/platformC/C++ -> finalreadonlyaudit andsealedreport. PriorR52andearlierpackagesimmutable. All authored persistentfilesapply_patch; compiler/generatedstdoutcopies allowed. Guards preserveexistingunrelatedfilesandbackups.

IndependentworkerA: complete raw/control/indirect register contracts andcounter wrap/noextra-success paths. WorkerB: ELFactualsymbol/reloc schema/nativeintegration/old-bodypreservation. Native compilation only afterdeclaredsourcefreeze; eachworkerownsaseparatefolder, sealsonce afteractualcopy.

## Boundaries

Offline only; no network/API/uploads/install, targetexecution/emulation,hardware/BLE/CAN/UART/SPI/Flash. Do not inspect bodies13EFC/13F00,13E6A,19736/18CAA,935C/9312/9298,87C4/85E2,16C6C/13B5C/170E2. AEEC,1051C,new1041A remainaddressonly. Noopaque1A334 contents/standalonehash,initializeddata,RFlookup orcallbacktable contents; no newdata-content scope. No dummycallees,guessedRAM/ROMallocation,timeouts/clampsorsuccess. ServerV4.1.00 remainsfixed; MCU/PCB/ROM/physicalV4.1.60/layout/IRQ/stack/BOOT/OTA acceptanceunproved. Fullreplacementvshybridunresolved; noflashableBINclaim.

## Resolved existing body identity

Raw 106AC AUIPC/ADDI resolves to1049A, already reconstructed as private tsl9_rf_cancel_1049a (20B) in target_rf_timer.c. Expose one strong hidden same-body alias tsl9_internal_rf_cancel_1049a; no duplicate body and no neworiginalscope. RF timer source/verifier join eight backup files. Expected21 of22priorcomponent rawSHA unchanged; RFtimer containeralonechanges. New1041A remains opaqueaddress. Thiscorrects the initial symbol-mapping gap, not any raworacle.
