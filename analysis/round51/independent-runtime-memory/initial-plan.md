# R51: reset memory contracts and duplicate C790 origin correction

Goal remains a C/C++ firmware BIN accepted by original BLE OTA and booting on original hardware; no milestone substitutes for that objective. Previous goal turn was actual progress (R50 source/compiled/evidence delivery).

## Baseline

Current product284files/205inputs; manifest a16c71a0e773366535de81cf0058dfff3a8b3d682c29e28b897942d6cc93bfc6, verification1f2b5dcc658d8d6dac2b1f3fe08504d9f8ba11faa3e28f33a0f04c3dd6c33698, sidecar4302aa29f0ca65a8e77dc83891defec300399a34b48756f0e3b20ad6ee76cff7, delivery58dc0cfab63cdea0b35d11437bcdbda748a6e9356d52bf9839aa86ffd9d74aca.
21objects,41public+15hidden/55UND/615reloc,229physical/244FUNC names. Preserve R23..R50 sealed packages. Stage exact members with8overwritten-file backups. No Git.

## Questions and deliverables

1. Decode only Runtime183FE..18492 and BOOT2BD8..2C6C,40instructions/148B each, using fresh r2/raw and independent static C/C++ recognizer. No target execution/emulation.
2. Establish reset's actual GP/SP,copy source/destination,end/BSS,vector,clock/main/ROM targets and arithmetic invariants. Runtime observed data1A7E0 ->20004000..20004088 (136B), BSS20004088..2000C950 (35016B). BOOT observed3E90 ->20004000..20004068 (104B), BSS20004068..200099A0 (22840B). GP20004000/SP20010000 common. Numeric gaps toSP are not physical free stack proof.
3. Add an offline C11/C++17 static reset-layout recognizer plus range classifier and meaningful invalid/truncated/unaligned/overflow/cross-boundary fixtures. Reads148code bytes only, no initialized data contents. This analyzer is host tooling, not native firmware functions or an emulator.
4. Derive every current43layout/data UND origin from selected already-reconstructed oracle references plus reset6fields; preserve source provenance and content opacity. New fact: __tsl9_bridge_slots_c790 and existing __tsl9_config_records both origin2000C790. Correct bridge AUIPC relocation to existing __tsl9_config_records, remove duplicate UND, do not allocate/alias new objects or assert complete structural identity.
5. Keep2bridge functions/165instructions/470B and5reloc unchanged in original semantics. Update actual native unit/platform verifiers and oracle symbol binding. Anticipated21objects/41public+15hidden/54UND/615reloc,229physical/244names;20oldraw hashes identical, only bridge symbol container changes. Existing body/reloc/15aliases/RO353/vector82/62/IRQ/MEPC must remain.54UND=42layout/data+3directcallee+9callback refs.
6. Host C/C++ RED then GREEN, native alias old-expectation RED then corrected GREEN; integrate native2runs+platform2runs (440bodychecks) plus2host stages. Destination integrity+2host+2unit+2platform=7runs. Anticipated290productfiles/209modelinputs and8backups.
7. Independent scopes: r27_packet_contract owns Runtime reset/ranges and exhaustive origin/alias provenance; r27_reply_contract owns BOOT reset and Runtime-vs-BOOT compatibility differences plus independent host parser fixtures. Each independently verifies native relocation correction and21object preservation once freeze is notified. Exact producer284/205 must stay historical; actual290/209 is separate. Seal workers only after actual product-copy notice.
8. Full read-only delivery audit, active goal and no BIN claim. Do not automatically turn original bounds into final replacement linker allocations: source data bytes, physical RAM/ROM, reset effects, callback installation, stack/IRQ, V4.1.60, full-replacement versus hybrid and image/OTA acceptance remain unresolved.

## Boundaries

Offline static reads, authored host checkers, cross compile and ld.lld-r only. No original/rebuilt target execution/emulation; no network/API/upload/install or hardware/BLE/CAN/UART/SPI/Flash. Do not inspect13EFC/13F00,13E6A,19736/18CAA,935C/9312/9298,87C4/85E2,16C6C/13B5C/170E2 bodies; AEEC stays address-only. Never read/hash opaque1A334 separately; retain disclosed R48 history. Never read initialized .data payload, BLE callback table or lookup/secret contents for this scope: origin metadata only. No dummy callees, guessed allocations/success/timeouts. All authored files apply_patch; destination mutations/compiles scoped escalation.
