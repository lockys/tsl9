# R47 independent CAN filter descriptor/controller contract

Status: static audit, independent unit RED/GREEN and frozen platform/alias review complete. Parent confirmed actual R47 product copy; the final read-only seal follows product copy and precedes analysis copy. Two complete bodies are independently interpreted, three route/SPI bodies metadata-only here.

## Evidence and boundary

Runtime V4.1.00 base0x8000 SHA256`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`; canonical SHA256`82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`. No claim covers the screenshot's V4.1.60. `static-evidence.json` retains full bounded raw bytes and two fresh read-only r2 outputs matching raw/canonical exactly:12780..12820 is60 instructions/160B;188F6..189F8 is79/258. Total139/418. Every post-RET branch at189AE..189F6 is included; adjacent18804/189F8 bodies are not expanded.

Initial product manifest`f8158c651e59a8b2a6694b55cf1963da2550c6576ccda4c7b3680bc68fd522fb` was guarded and all264 member sizes/hashes checked, with193 model inputs. The fixed source identity is preserved as original-artifact evidence, not inferred from current reconstructed code.

## 12780: scratch, descriptor and14-bank loop

176B frame. Saved s4+152,s3+156,s2+160,s1+164,s0+168,ra+172. Scratch at sp+32..143 is112B; descriptor at sp+12..31 is20B. Gaps0..11 and144..151 are not written by this body. First freshly load function pointer[0x40048] at12784 before allocating the frame, then snapshot raw a0 source in s1 and raw a1 length in s0. Invoke at127A0 with `(sp+32,0,112)`.

For the second call, a2 starts112. Compare **raw unsigned32** saved length with112; only when<=112 replace a2 with its low8 bits (which are then equal to the raw length). Fresh-load pointer[0x4004C] at127B6 and invoke127BC with destination sp+32, original source s1, a2=min(raw length,112). Do not truncate the original length before the unsigned comparison. Zero length still performs the call. No null guard exists. Both are memset/copy-shaped operands; ROM identity, units, actual effects, return and physical binding remain unproved. Scratch zeroing/copy completion is conditional on those opaque contracts.

After return, iterate bank0..13 exactly once each on normal callee returns, consuming8 scratch bytes per bank. Read four LHU at current scratch offsets0,2,4,6 before descriptor stores. The exact per-iteration store/order is:

1. SW0 to descriptor+8..11; SB current bank to+10; increment bank counter.
2. Shift all four input halfwords left5; set a0=descriptor; mask next counter low8.
3. SW0 to descriptor+12..15; SB1 to+11.
4. SH shifted values to descriptor+0,+2,+4,+6, in that order; each truncates to16 bits, so only input bits0..10 survive.
5. SW1 to descriptor+16..19; advance scratch pointer8; direct4B JAL at12808 to188F6; test bank counter against14.

Thus all20 descriptor bytes are initialized each iteration: u16[8]=0,u8[10]=bank,u8[11]=1,u32[12]=0,u32[16]=1, and four shifted halfwords. This does not prove the scratch contents are known if an opaque ROM provider failed to supply them. No new identifier validation or mask is added beyond the actual shift/SH truncation.

The controller leaves a0 unchanged, so normal final a0 remains the last sp+12 descriptor address. The caller then restores its176B frame; that raw address no longer has descriptor lifetime. It is incidental register state, not a valid typed returned pointer or success result. No fake native SP may be invented by a host model. A naked native reconstruction can preserve the actual register behavior without claiming a portable typed return.

## 188F6: fresh register sequence and bank arithmetic

No stack/direct callee; input a0 descriptor remains unchanged through RET. Base B=0x40006400. All MMIO accesses are32-bit LW/SW; descriptor reads retain LBU/LHU/LW widths.

Fresh LW B+512 (40006600), LBU descriptor+10 bank, set bit0 in the register and SW. Compute mask=`1 << (bank&31)` by native RV32 register shift. Independently fresh LW B+540(4000661C), clear that mask and SW, disabling the selected activation bit before later fields are considered. The bank is snapshotted once as a full unsigned byte: register-bit shifts use only low5 bits, but data addresses use **full byte bank*8** at40006640+bank*8 and40006644+bank*8. No range check protects bank>=14 or>=32. Bank32 aliases bank0's mask while addressing a different data pair; do not make the address use bank&31.

Read LBU descriptor+12. For0: fresh LW B+524(4000660C), LHU descriptor+2, clear scale mask/SW; read LHU+6, compute bank address, then LHU+4 **before** the first bank SW. Write first word`u16[6]<<16 | u16[2]`. Only afterward read LHU+0 and write second word`u16[4]<<16 | u16[0]`. Data read order2,6,4,0 must survive live/aliased input.

For1: fresh LW scale, LHU+2, set scale mask/SW; LHU+0, compute bank address, then LHU+4 before first bank SW. Write first word`u16[0]<<16 | u16[2]`. Only afterward read LHU+6 and write second word`u16[4]<<16 | u16[6]`. Data read order2,0,4,6. For other byte values, skip the scale RMW and both data-bank writes, but continue all later mode/FIFO/activation/global-exit handling. Do not turn this into whole-function rejection.

Read LBU descriptor+11: zero clears mode mask via fresh LW B+516(40006604); any nonzero sets it via its own fresh LW. Both converge to SW1896C. Read LHU descriptor+8: zero clears FIFO mask via fresh LW B+532(40006614); exactly1 sets it via a separate fresh LW; any other halfword skips FIFO register access. Then read **full word** descriptor+16: only exact1 freshly reads activation4000661C, OR mask and SW; other values leave the activation disabled by the entry update, subject to unproved external changes.

Finally always fresh LW40006600, clear bit0 and SW, then return unchanged a0. Entry sets the bit and exit clears it rather than restoring its prior value. Do not cache the entry read for exit or reuse the initial activation read for re-enable. `static-evidence.json` separately enumerates all10 actual fresh register-read sites and12 register-write sites across branches. There is no physical completion poll, boolean result or proven hardware success.

## Native acceptance and unresolved boundaries

No PCpair occurs in either body. The only direct edge is12808,4B JAL rd1 to actual188F6. Expected one R_RISCV_JAL relocation in the two deep bodies;414 original bytes must match literally, with only the4 symbolic bytes masked after target/opcode/rd/addend proof. The rest of the5-body730B cohort is outside the semantic review. New shared SPI helper aliases must be strong hidden references to existing exact bodies, not duplicate implementations.

After native freeze, retain genuine RED/GREEN inputs; crosscompile authored C11/C++17 and parse ELF, without executing target code. Preserve old native bodies/aliases/raw objects/vector/readonly data, inspect actual product-copy phase, then seal once. No new data allocation is planned.

## Retained native verification

Frozen `target_can_filters.c` SHA256`89eb8cf33d58e67c18999d3b428f1eb97daa290f568a7918eeca1744031d70bc` and its header/verifier have exact genuine RED/GREEN copies guarded in `snapshot-manifest.json`. Actual independent RED C/C++ processes exit1 with two scoped body mismatches. GREEN processes exit0; each raw object2424B SHA256`012083bb9b7e69c50bd8dd2f22de04184cb6448ee4d564e13696212790791bd3` contains5 functions/730B,1 public definition,3 unresolved symbols and9 R_RISCV_JAL relocations, no PCpairs, writable/allocated non-executable data or RELAX. The two deep bodies match414 literal bytes plus the separately proved12808 JAL-rd1 to actual188F6. The other three bodies remain metadata-only here. Parent's later ld-r unit2824B is a different artifact stage.

`integration-execution-status.json` retains actual artifact-checker exits0/1/1/0/0: platform, TX alias RED C/C++, TX alias GREEN C/C++. RED fails only for all three absent aliases while old19 named functions/17 physical bodies/37 relocations and data remain identical. GREEN succeeds with all three aliases GLOBAL/HIDDEN STT_FUNC at the actual old section/value/size: write16652=96B,wait16750=84B,write-reg167A4=76B. It adds no physical body. GREEN TX unit6724B SHA256`97854f59f50c30d399574a3c97f45618313bcdfae9098480872e477d29c64165` in both languages. These checkers parse genuine retained parent artifacts; they do not compile or execute target code.

Full18-component C60524B SHA256`e6419ede9173f6a05dd99481811c55fd44d2650e45b4f57b329005d4faee2323` and C++60644B SHA256`f10f25a95221cb49bbc22f67189aaf9e3fa07c8b53ac258a8fa57044c90e92c9` pass independent parsing. Each has38 public+13 hidden definitions,35 unresolved symbols,481 relocations,187 physical bodies/200 function names. All previous182 physical bodies/192 names retain literal bytes. Of17 old raw objects,16 retain exact SHA; only TX changes for aliases, with old bodies/relocations/data preserved. All13 hidden aliases,82-word vector block/62 targets and353 readonly bytes remain identical in meaning/data. No new data/layout dependency or allocation is added. Two prior CAN-consumer calls now resolve to actual1290A.

Platform snapshots preserve38 native sources/dependencies plus2 compact producer receipts (40 copies), guarding the Runtime without copying it. Alias snapshots preserve6 exact C/header/verifier preimages plus4 producer receipts and platform freeze. Parent RED snapshot retains C/verifier; its unchanged header is verified against the RED producer's original hash before copying it separately, never substituting GREEN C for RED C. Final audit will also check parent compiler/linker identities and match the new platform raw component to the independent raw unit object.

## Final phase

Parent confirmed guarded R47 product copy:269 manifest members/196 model inputs, current manifest50631B SHA256`f2e1354567887ed5b10645abbf727b55910c9ee653f214e6ed04f9959a4c4b69`. The final auditor independently verifies every269 member size/SHA and the actual current manifest identity. This is static file integrity, not target behavior verification. The initial264-file/193-input attestation and historical native producer receipts keep their actual R46/`f8158c65...` identity, bound to exact prior-product manifest. Root/destination verification remains separately owned by the parent. This package seals after-product-copy/before-analysis-copy without later results being backfilled.

Unresolved: physical MCU/pins/controller/ROM/RAM/IRQ/stack ABI, atomicity and concurrent register behavior, actual bus semantics/success, final layout/short jumps, final image and OTA compatibility. No original or rebuilt target execution/emulation, network, hardware, BLE/CAN/UART/SPI/Flash operation or excluded identity/secret/callback-body inspection occurred.
