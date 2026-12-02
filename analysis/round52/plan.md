# R52: complete14AF8 dispatch body and relative jump tables

Goal remains the original-hardware BLE-OTA-flashable C/C++ BIN. R51 was actual progress; it did not prove hardware or OTA completion.

## Authoritative baseline

Current290product files/209model inputs; manifest89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50, verification8f77fc839fccfcb55262959691812f716dd3722339ed756d72f21f1f1d71d8c8, sidecar68ca04a52f6c4e7f6867f20188dc62aa76d25aba760c68a4ffa7ab96753a484c, deliverya1eaa1055e8ab829012875475bd62ac9362b0c2cf4121e57c9f567b4aac3cdff.
21objects,229physical/244FUNCnames,41public+15hidden/54UND/615reloc,RO353B. Destination stays C:/Users/locky/Documents/projects/re-tsl9. Stage exact product and8overwritten-file backups; preserve R23..R51 sealed packages. No Git.

## Complete bounded cohort

- Private mode reader8294..829E:3instructions/10B. AUIPC+LBU uses original2000BFB1, represented by existing__tsl9_state_bfb4 withaddend−3; no new allocation or struct assertion.
- Public14AF8..1524E dispatcher:654instructions/1878B, including all internal blocks and finaltail. 79external direct edges target69distinct addresses: private8294, existingTX C544,67otherwise-unreconstructed callees. Do not inspect their bodies or manufacture implementations.
- Two readonly relative-offset tables ONLY:1A33C..1A358(7words28B),1A358..1A378(8words32B). All15ordinal targets are instruction boundaries inside14AF8. Keep duplicates and order. Read no neighboring bytes, especially opaque1A334.
- Root5I pairs:2defined table references and3opaque-address references to1051C. Mode1I LBU pair toBFB4−3.1051C content/role remains opaque and is not classified as a callback/function from call-site address evidence alone.
- Root C544 tail uses a new strong-hidden same-body alias to existing206B TX body. No duplicate body.
- Anticipated new unit2functions/657instructions/1888B;79four-byte JAL(rd1/rd0),6I pairs,15table fixups expected ADD32/SUB32 pairs. Record actual compiler relocation schema before accepting it. Finite tables/data/controlflow proof, never guessed schema.
- Complete native dispatch main body is progress but opens67named direct dependencies plusoneopaque address reference. Do not present increased explicit UND as newly working downstream features or hardware success.

## Implementation and validation

Add target_dispatch.c/.h and strict unit verifier. Genuine root-stub/literal-table RED must fail body/table fixup checks; complete GREEN must prove all nonrelocated instructions, exact direct edge targets/rd, allHI/LO anchors/addends, and every table entry's expression/ordinal/case-offset using actual relocation schema. C/C++ freestanding RV32 assembly within C functions; no target execution/emulation.
Append hidden alias tsl9_internal_tx_apply_c544 to existing TX only; strict missing-alias RED and GREEN must preserve17old bodies/6oldaliases/37reloc.
Integrate22nd object. Anticipated42public+16hidden/121UND/736reloc,231physical/247FUNCnames,RO413(353+60). Preserve all229old physical/244names/15aliases,20of21old raw SHA unchanged (onlyTXaliascontainer changes),vector82/62/IRQ/MEPC and existinghost tools untouched.
121UND anticipated42layout/data+69directcallee+9callback-address refs+1opaque-address reference. These are symbol/reference categories, not feature completion counts.
Main bodychecks anticipated444=2+2+220+220; extraTX alias RED/GREEN fourruns68oldbodychecks. Destination integrity+newunitC/C++ +platformC/C++=5runs. Sourceproduct anticipated295files/212modelinputs with8backups.

## Independent questions

r27_packet_contract owns all14AF8 controlflow, original79edge targets/rd, mode8294 load/unsignedguard/rawreturn/tail contracts and role-unknown1051C address references; no downstreamcallee bodies/vehicle-effect assertions.
r27_reply_contract owns twoexact RO tables/table-driven controlflow destinations and native ADD/SUB relocation expressions, C544 same-body alias and old platform preservation.
Both may independently compile frozen copies and verify full raw/binding; do not cross-edit sources/oracles or sealed prior packages. Wait for source/nativefreeze then actualproduct-copy notice before final sealing. Historical290/209producer must not be relabeled current295/212.
After guarded product copy, actualdestinationverifications, worker seals, package identity/link preflight, exact analysis copy and final readonly audit, write actualdeliveryreceipt and keepgoalactive.

## Safety and evidence boundaries

Offline static reads/host-authored checkers/crosscompile/ld.lld-r only. No original/rebuilt target execution or emulation, network/API/upload/install,hardware/BLE/CAN/UART/SPI/Flash. Do not inspect13EFC/13F00,13E6A,19736/18CAA,935C/9312/9298,87C4/85E2,16C6C/13B5C/170E2 bodies. AEEC and1051C remain address-only. No opaque1A334 content/standalonehash, initializeddata payload, callback/lookup table content. The two explicitly identified branch-offset tables are code-controlflow metadata and the only new data-content scope. R48 disclosed history stays immutable.
No dummy callees, guessedRAM/ROM/stack success/timeouts/clamps. Source remains serverV4.1.00, physicalV4.1.60/MCU/PCB/ROM/RAM/GP/IRQ/stack/final placement/image/OTA unverified; full replacement versus hybrid remains unresolved. Never infer vehicle behavior or safety effects from dispatcher routes alone. All authored persistent files apply_patch; destination mutation/compile via scoped escalation.
