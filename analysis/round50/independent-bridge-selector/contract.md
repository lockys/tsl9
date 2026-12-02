# R50 independent bridge selector

## Authority and exact scope

Deep scope is only fixed Runtime 82C8..8386, half-open, 69 instructions/190 bytes. Server V4.1.00 base8000 has whole SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; canonical SHA256 82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. static-evidence.json records independent fresh r2 pDj190, bounded raw bytes and all69 canonical comparisons, as well as the parent's existing fresh-82c8.json identity. The deep canonical scope is complete. Peer8CFA was initially described as having a gap in the parent's plan because of an incomplete tool preview. That inference was rejected. New peer-byte-evidence.json independently compares the original canonical file directly: all96 records/280 bytes/opcodes/widths match fresh r2 and raw, with no observed gap. Canonical was never modified. This is peer byte/binding evidence, not a deep queue-semantic review. The original initial plan and static producer identities remain preserved.

The terminal RET8380 does not end this function. BEQZ at8362 targets8382, sets index1, and the two-byte C.J at8384 returns to82FE. All four suffix bytes are in scope. The two candidates are index0 and1, not an unbounded search.

## Frame and entry snapshots

ADDI sp,-64. Stores s3+44, s1+52, s2+48, s4+40, s5+36, s6+32, s7+28, s8+24, s9+20, RA+60, s0+56 in the exact original order. P=s1 receives entry a0; index=s2=0, accumulator=s4=0; s5 is the external RAM address2000C790; s3=0000FFFE, s6=2,s7=8; s8=entry a0+3 (raw32 wrap), s9=40000. These are register snapshots, not a copied input buffer.

Candidate base R = C790 + (index <<2). Each selection reads LHU[R+2], then only if it differs from FFFE reads LBU[R+5], requires2, then LBU[R+4], AND255, requires nonzero. The offsets4/5 extend beyond a four-byte stride. Do not recast this as independent six/eight-byte structs. Actual consumed field windows are C792..C795 and C796..C799; nominal record windows with base through+5 overlap the next stride's base bytes. No size/allocation/struct ABI follows from this address relation.

Only after those predicates does 831E read LBU[P+2]=L0. At8322 it assigns s4=the captured active byte, then8324 rejects unsigned L0>8. Assignment therefore survives a rejected length. A later ineligible candidate does not reset s4. A0 at836A is the live s4, not a boolean, count of builder successes, or builder return. If no candidate passes initial predicates, initialized s4 is zero. The “last captured active byte” interpretation presumes the external callees respect the expected saved-register ABI; physical ROM ABI remains unverified.

## Accepted-length branch and byte order

For L0<=8, including zero:
1. LHU[P+0] gives H; LBU[P+11] gives F; a1=s8=P+3.
2. SB low8(H) to sp+5 first at8332.
3. Compute (H>>8) OR (F<<4); SB its low8 to sp+4 at8340. This is OR and byte truncation, not addition or a validated vehicle protocol interpretation.
4. Fresh32 LW [4004C] at8344; a0=sp+6; a1=P+3; a2 remains captured L0; JALR a5 at834C. The call's shape requests a copy of L0 bytes, at most8. Overlap/copy behavior, span validity and physical ROM completion remain unproven.

The body does not zero the stack. Only sp4/5 are explicit header stores and conditionally on copy completion sp6..(5+L0) is supplied. At most sp6..13 is copied. sp0..3 andsp14..19 are not initialized by this body; saved values occupy20..63. Do not manufacture a 64-byte initialized payload.

Immediately after normal copy return,834E freshly reads LBU[P+2]=L1 and8352 freshly reads LHU[R+2]=H1. These values are not reused L0 or the initial selection handle. It passes:
- a0=H1 (fresh halfword)
- a1=192
- a2=sp+4
- a3=L1+2 (raw32 scalar range2..257)
- direct4-byte JAL835E to8CFA.

There is no new L1<=8 check and no recheck H1!=FFFE. Thus the caller alone does not establish that every byte denoted by the later length was initialized by its earlier copy. This is a caller limitation; whether a callee subsequently accepts, rejects or dereferences that span is the other worker's evidence scope. No physical out-of-bounds execution is claimed. Input/source/stack/record aliases or external state changes cannot be optimized away as if all reads were one snapshot.

The builder return has no local result test. Control proceeds to8362 and either attempts the second candidate or restores the frame. RA/s0 are restored first; a0=live s4; s1..s9 andSP follow; RET8380. No rollback undoes first-candidate or copy effects if a later call does not return.

## Relocation and integration obligations

One genuine HI23/LO24_I pair at82E8/82EC computes2000C790 (s5), addend0, low anchored to its actual AUIPC. One4-byte JAL rd1 at835E targets the real private8CFA. Normalize only12 relocation bytes; remaining178 bytes, including the post-RET C.J and all predicates/fresh reads/widths/stores, must match literally.

The unit includes peer8CFA by byte/binding metadata only. Its original B18C reference reuses existing __tsl9_ble_state; C790 is one new external layout dependency. No synthetic allocation or ROM implementation is allowed. Integration must keep all20 old raw objects, old227 physical/242 FUNC names,15 aliases, readonly353B and vector82/62 unchanged, and bind the old82C8 caller to its real definition. Those are verification obligations until actual frozen artifacts pass.

## Unknowns and safety boundary

No original or rebuilt target execution/emulation, network, hardware/BLE/CAN/UART/SPI/Flash. No protected identity or callback bodies. No opaque1A334 content read or standalone digest. Whole-input digests are streaming identity checks. Original physical gp/RAM/ROM/stack/IRQ/OTA ABI, MCU/PCB and V4.1.60 equivalence remain unknown. Raw static data flow does not prove physical copy, transmission or success.

## Actual frozen native verification

Independent C11 and C++17 compilation produced raw objects1732B, SHA256 741eb277112643f78c4cbf90fd3c2a7bf141c691ccaa4b3726e22c29d1de8cff (both languages). These are distinct from the parent's1972B ld-r standalone unit. Genuine RET-stub RED runs returned actual1 with both bodies mismatching; GREEN actual0 reproduced all470 bytes except20 strictly proved relocation bytes: own selector190B with one pair/oneJAL and peer framing280B with one pair, verified only for bytes/binding. No wider masking or dummy allocation is used.

The full21-object C platform is76032B/72f6141ec85d38e105c879fabf2eed72f9d061744f1f00e54bb2e53679480670; C++76152B/2ab34fdfb910cdfa8b80064d8db8fff4c0b198b7f2c62d462540a8b871905415. Old242 names/227 physical bodies,15 aliases and all20 prior raw-object SHAs are preserved. Current244 names/229 bodies,41 public plus15 hidden,55 UND and615 relocations are actual ELF metadata. Readonly353B and vectors82 words/62 target map are unchanged. Existing CAN consume12A68+88 now targets the defined82C8. These results remain relocatable static reproduction, not a final image, target run, radio transmission or OTA proof.

Initial input copies preserve the exact plan before preview-gap correction and the parent's original82C8 fresh record. Parent historical-producer/plan-initial.md is an exact preimage binding; current capture-notes.md records why the earlier gap inference was rejected. No producer is relabeled, and canonical remains unchanged.


