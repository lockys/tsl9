# R54 mode-transition and CAN-filter setup native family

Goal stays original-hardware C/C++ firmware accepted by original BLE OTA. R53 was progress: 8native support functions and4 closed direct dependencies; hardware/BOOT/finalimage remain unproved. Current root300files/215inputs manifest41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac; verification7f6743c11927378952de9add555f38541a1fda7f5e364fc4f19800f040eb2a7b; R53deliveryc9fccbd8bbc2fa512a45a5a715c0434388ce605dd39cb8585ed84bd6c038acb7.

## Exact new native code scopes

-10586..105C8 (66B): shared clearing/cancellation coordinator.
-105C8..1063C (116B): mode-transition coordinator preserving13B5C call.
-12820..12864 (68B): fourteen-record configuration loop. Do not include existing12864 body.
-128EC..1290A (30B): original channel path. Do not include existing1290A.
-1291C..129D8 (188B): complete seven-way mode setup including allpost-RET cases.
-16B20..16B48 (40B): original low-byte channel predicate/setup.
-16B48..16B78 (48B): original register-data preparation wrapper. Exclude following16B78.
-19944..199FA (182B): complete copy primitive; exclude199FA illegal/padding and199FC payload.

Total738codebytes. Raw/freshr2/fullcanonical andinternal-controlflow boundary proofs required. Canonical exploratory previews deliberately showed why12820..128EC and128EC..1291C were enclosing ranges, not singlefunctions; production must use exactspans above.

Only new data-content scope: branch-offset table1A318..1A334, exactly7signed32words/28B. Decode base+signedoffset, requirealltargets within1291C instruction boundaries, preserveordinals/duplicates andactual ADD32/SUB32 nativeexpressions. End exactlybeforeopaque1A334; read no neighboringconstant.

## Shared bodies and unknown operands

Reuse existingprivate bodies via8stronghidden aliases, withsame section/value/size/type:
- featureinit AF18(78B),D0CC(22B),FEE4(18B);
- CANfilters12780(160B),188F6(258B),16A38(232B);
- schedulerGPIO9ACE(18B);
- dispatchcontrol1063C(6B), discovered as105BA/105BE callback operand and already reconstructed inR53.
Existing1049A/908E/9102 aliases andpublic8202/9B14/1290A reused. No duplicate implementations. Original13B5C stayshonestlyUND, no body inspection orbypass.

104AE is an opaque address operand, and199FC an opaque source operand withcaller110B length. Theircontents are not admitted forfreshreads orreconstruction. Disclosure: initialcanonical-only preview of104AE instructions was seen while choosing the scope; thisdidnotread itslookup payload,compile theframe generator orexecute target. Preserve thishistory; do notclaim104AE body wasneverviewed.1051C/1041A/AEEC retain earlieraddress-onlylimits. ExistingstateBFB4 offsets are onlynumericcontracts, notnewRAM/structallocation.

Threepublic entries105C8,1291C,19944; fiveprivate10586,12820,128EC,16B20,16B48. Pending actualnativecounts:24components;4intentionalaliascontainers change, so19of23oldrawcomponent hashes are expectedunchanged. Derive independently; alloldfunction bodiesmustremainbitidentical. Do nottreat forecasts asproof.

## Evidence and delivery

Strictnativeunitchecker RETstubRED inbothlanguages beforeimplementation, thenGREEN exactfullbodies/relocs/tableexpressions. Eachnew sharedalias hasamissing-alias RED andpresent-alias GREEN provingalloldbodiesunchanged. Integrate24thcomponent, preserveallprior239physical/256names/17aliases/413RO/vector82/62 andsourceguards. IndependentworkerA raw/control/contracts; B ELF/table/alias/integration. Compileonlyafter declaredfreeze, ownfolders, sealonceafter actualcopy. Productcontinuesfixedre-tsl9; backupsinclude4changedCunits/4verifiers plusbase6files=14. No Git, no unrelatedsettings.

## Boundaries

Offline only: no network/API/uploads/install, targetexecution/emulation,hardware/BLE/CAN/UART/SPI/Flash. Do not inspect protected bodies13EFC/13F00,13E6A,19736/18CAA,935C/9312/9298,87C4/85E2,16C6C/13B5C/170E2. Noopaque1A334 contents/hash,initializeddata payload,RFlookup orcallbacktable contents. The28B branchtable is theonly newdata exception. No dummycallees,guessedRAM/ROM,success,timeouts orclamps. SourcefixedserverV4.1.00; originalMCU/PCB/ROM/V4.1.60/memory/GP/stack/IRQ/finalimage/OTA unproved; fullreplacementvshybrid unresolved. Neverclaim flashableBIN fromET_REL. Allauthoredpersistentfilesapply_patch; destinationwrites/compiles scopedescalation.
