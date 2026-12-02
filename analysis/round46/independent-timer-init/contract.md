# R46 independent Timer initializer contract

Status: bounded static audit, independent native unit RED/GREEN and frozen alias/platform review complete. Parent confirmed actual R46 product copy; final read-only seal follows product copy and precedes analysis copy. Six Timer bodies are independently interpreted; six RF bodies are metadata-only here.

## Sources and exact boundaries

Runtime base0x8000, server V4.1.00 SHA256`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`; canonical SHA256`82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`. This is not the screenshot's V4.1.60. `static-evidence.json` retains only the following complete raw bodies, their decoded instructions and six fresh read-only r2 invocations matching raw/canonical exactly.

| Range, right endpoint excluded | Instructions | Bytes |
|---|---:|---:|
|9388..93CC|19|68|
|93EE..9432|24|68|
|9432..94CC|54|154|
|9770..977C|5|12|
|9936..99C6|48|144|
|1049A..104AE|5|20|

Total155 instructions/466B. Both `0x9486` fill-loop and `0x949C` larger-count branches belong to9432. They are not independent functions. No adjoining body or opaque callback body is inspected. Initial current product R45 manifest`06afee503c46fdb347e97610262acf4399a5cdf30494830d855e42d33a19226c` was guarded and all259 member sizes/SHA checked, with190 model inputs.

## 9388: conditional Timer start

Fresh-read the configuration pointer from gp+84, then LBU pointer+2 at938E; only afterward fresh LBU Timer-state+4 at9396. OR the bytes; if zero, return without state/MMIO writes. No null guard is present. If nonzero, perform SB0 to state+6, SB0 to state+5, SW0 to state+0, in that order. Then SH0 at0x40000424; fresh LHU at0x40000400, OR1, SH back. The state+4 gate itself is preserved. a0 is not modified by this body.

## 93EE: allocation wrapper

16B frame, s0 at sp+8 and ra at sp+12. Snapshot original raw32 a0 count in s0. Fresh LW old pointer from Timer-state+16. Only when nonzero: freshly load ROM-table pointer[0x40068] and call it at9408 with that old pointer; after return SW0 to state+16, SW0 to state+12, then call original93CC stop. A null old pointer skips both clears and stop. These operations cannot be moved before the opaque free call.

Compute raw32 a0=`count*6` (RV32 multiplication wrap); freshly load pointer[0x40070] at942A, restore saved registers/frame, and tail JR to it at9430. No allocation limit, zero-initialization, pointer validation or allocator behavior is proved. The new pointer is not stored in this wrapper. The source establishes free/allocate-shaped ROM operands; actual ROM binding, completion/effects and ABI remain unresolved.

## 9432: record schedule construction

16B frame: s1+4, s0+8, ra+12. Compare **original raw unsigned32** a0 against19 before any truncation; s0 retains that original input. For N<=19, s1=N&255, allocate `((s1+1)&255)*6` through93EE. Under this branch it is6..120 bytes. Immediately SW returned a0 into Timer-state+16, before testing null. Null returns with saved frame restored, without start.

For non-null: load constants3000,40,80. Repeat N times from allocated base. At9486 increment the counter first; then SH3000 at+0, SH40 at+2, SH80 at+4; afterward low8-mask the counter and advance the pointer6. At9470, compute sentinel pointer using original s0*6 plus allocation base; SH0 only to its first halfword. Its remaining4 bytes are not initialized by this body. Restore registers/frame and tail9484 to9388; a0 remains allocation result because9388 does not modify it.

For raw input>19, allocate exactly2*6=12 through93EE; store return to state+16 before null test. If non-null, SH3000 at+0, SH low16(original raw count) at+2, SH0 at+4, SH0 at+6. Bytes8..11 are not written by this body. No upper bound or semantic duration conversion is established; values such as0x10000 truncate to0 at+2. Merge into the same restore/start tail. Allocation failure still leaves the stored pointer0. Caller initialization does not imply the opaque allocator zeroes any unwritten bytes.

## 9770: selector wrapper

Input a0=0 maps to2; any nonzero raw input maps to250. Tail jump to9432. This is the actual branch criterion and raw mapping; no inferred user-facing feature is assigned.

## 9936: Timer register initializer

Fresh-load ROM pointer[0x40048] before allocating its16B frame, then invoke with a0=Timer-state base0x2000BEBC, a1=0, a2=20. Units and actual fill effects remain unproved. Fresh LW0x40010004, OR0xC00 and SW back. Call existing9A02 GPIO wrapper with raw `(a0,a1,a2)=(0x40011000,256,24)`; no physical pin/MCU meaning is claimed.

Fresh-read global word gp+112; unsigned-divide by1000000, subtract1 in32 bits, explicitly retain low16 and SH at0x40000428. A global below1000000 yields0xFFFF. This arithmetic does not prove actual clock rate. Then preserve exact fresh halfword read/write order: LHU0x4000041C OR0x60/SH; LHU0x40000420 OR0x100/SH; LHU0x40000410 with explicit zero-extension/clear-bit0/zero-extension/SH; LHU0x4000040C OR1/SH. Restore ra/frame and tail to original93CC. No poll or confirmation of hardware success exists here.

## 1049A: self-address cancellation

SB0 to distinct unresolved state0x2000BFB4; do not promote it to a word store. Compute original self address0x1049A using AUIPC104A2 plus ADDI104A6(-8); tail4B JAL rd0 at104AA to original908E with a0 as that callback address. A relocated image must reference the actual new self function symbol with real HI20/LO12_I relocations. If assembler resolves the local delta and removes relocations, the proof must fail. Do not relax the oracle or retain the old numeric address.

## Exact symbolic references and native acceptance

Timer state base is0x2000BEBC, already an unresolved layout symbol. Pairs9392I(+4),939ES(+6),93A6S(+5),93AES(+0),93F0I(+0),940AS(+16),9412S(+12),9450S(+16),94A0S(+16),9944I(+0) all address that base with the indicated addends. Pair1049AS addresses0x2000BFB4;104A2I addresses self. Own total12 pairs=4I/8S. Preserve S opcode/funct3/rs1/rs2 and I opcode/funct3/rs1/rd, with every LO anchored to its actual AUIPC. No layout allocation or alias relationship is established.

Own direct edges:941A CJAL93CC,944E CJAL93EE,9484 CJ9388,949E CJAL93EE,977A CJ9432,9968 CJAL9A02,99C4 CJ93CC,104AA4B JAL-rd0 to908E. Expected8 edges and32 relocations in the six scoped bodies. Every compressed call/tail must preserve width and implicit rd. Of466 original bytes,352 must match literally;114 symbolic bytes are masked only after proving each actual relocation/opcode/register/target/addend/LO anchor, including the self reference. The whole12-body932B cohort is metadata-only beyond these six bodies.

Planned independent native work after freeze: preserve genuine RED/GREEN inputs, compile authored C11/C++17 without target execution; independently reject RED and prove GREEN scoped bytes/relocations. Verify three same-body strong hidden aliases93CC34B/821442B/908E116B and old native body/vector/readonly preservation. No new hardware layout, final image, flashable BIN or OTA compatibility is established.

## Retained native unit review

Parent froze `target_rf_timer.c` SHA256`bda59c199a7f692694c272a4c775ab876a172b3269d334f6ae7b5793c912f977`, header`95ab735c8ad6063ee1355f8dc38c57353085d43d1d7d7d83fef96d2b2c197543`, and unit verifier`a2eb0330128fa8065af1a70ca052843f6e5f9d32e505bbc33e28622f1bb54585`. `snapshot-manifest.json` preserves the six exact RED/GREEN native inputs and parent unit freeze receipt; source/copy hashes matched before testing.

Actual independent RED C/C++ processes exit1 with six scoped body mismatches each. GREEN processes exit0, each raw compiler object4752B SHA256`348758c7b72355a3d349d9799b24ec5cd1a12b948bd25295441d81df4997d10d`,12 physical functions/932B,3 exports,9 unresolved symbols,45 relocations, no writable/allocated non-executable data and no RELAX. The six deep functions match352 unmasked original bytes; twelve actual PCpairs(4I/8S) and eight direct edges pass separate opcode/register/rd/target/addend/LO-anchor checks. Self104A2 has real HI23/LO24 entries targeting the actual new `tsl9_rf_cancel_1049a` function. No oracle relaxation or verifier correction was needed. Parent's later ld-r unit5584B is a separate artifact stage, not our raw4752B object. Six RF body semantics remain unreviewed by this worker.

## Frozen alias and platform review

`integration-execution-status.json` retains13 actual checker exits: platform0, six alias RED1, six alias GREEN0. These artifact checkers independently parse genuine parent-produced objects and verify their exact RED/GREEN source preimages; they do not compile or execute target code. Each RED fails solely for its absent new alias. Each GREEN alias is strong GLOBAL/HIDDEN STT_FUNC at the old target's actual section/value/size; no new physical body is added. Peripherals preserve6 physical bodies/8 old names/46 relocations; transmit preserves17/18/37; RF queue preserves11/11/58. All prior named body bytes and relocation meanings remain identical.

| Alias unit | GREEN bytes in each language | New alias body bytes | GREEN SHA256 |
|---|---:|---:|---|
|periph|4284|34|`bc448c0e4b4954dde6e36ccfdbcc8fa72b330b0b3b039cc6a790b2c1be8c720f`|
|tx|6580|42|`8093a29be70275c35d2cc7769b0c6dedf61a00194e9e7ee7622ed7c8bba03875`|
|queue|6416|116|`e2c7caaf6951b47449dcdda6d8d4b097da6a17794d7c13fe2a572915b7d21ceb`|

`platform-bindings.json` independently parses17-component C58520B SHA256`c23a7063d064c54f341fa71bf900c15bbf81fe7ba645fe2c152a755b028c3399` and C++58640B SHA256`7a50bcdc765f5906c73f826d3f01b8827c652a04e593471121361554e7055c0a`. Each has37 public+10 hidden definitions,36 unresolved symbols and472 relocations; all six deep bodies, twelve PCpairs and eight direct edges pass their scoped proof, including actual self1049A. The original timer layout symbol is shared with the prior native components; the new state/callback references remain undefined and no RAM is allocated.

All prior170 physical bodies/177 named functions retain literal bytes. Of16 old raw components,13 retain exact SHA identity. Only peripherals/transmit/queue raw objects change for their aliases, with all previous body bytes, relocations and data preserved. Current totals182 physical bodies/192 function names include the10 aliases. The82-word vector block/62 targets and353 readonly bytes remain identical; no new readonly or writable data is allocated. Previous initializer callers at922E offsets30(type45) and52(type17), and CAN consumer12A68 offset190(type17), now resolve to the actual9936/17176/9432 definitions.

The platform snapshot preserves36 native source/dependency files plus2 compact producer receipts (38 copies), guarding the Runtime without copying it. Alias snapshots preserve18 exact source/header/verifier preimages and14 auxiliary receipts/identities. Final audit will also verify compiler/linker identities in the14 retained parent producer receipts and compare the new parent platform raw component with the independently compiled unit object.

## Final phase

Parent confirmed guarded R46 product copy:264 manifest members/193 model inputs, current manifest49696B SHA256`f8158c651e59a8b2a6694b55cf1963da2550c6576ccda4c7b3680bc68fd522fb`. The final auditor independently checks all264 member sizes/hashes and current manifest identity. This is static file integrity, not target behavior verification. The source-baseline259-file attestation and native producer receipts retain actual R45/`06afee50...` identity, bound to the exact prior-product manifest; they are not relabeled as R46 producer runs. Root/native destination verification is separately owned by the parent. This package seals after-product-copy/before-analysis-copy, with no later results backfilled.

All work is offline static evidence. No original/rebuilt target execution or emulation, network, hardware, BLE/CAN/UART/SPI/Flash operations or identity/secret/callback-body inspection occurred.
