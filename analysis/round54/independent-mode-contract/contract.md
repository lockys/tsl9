# R54 independent mode/control/copy contract

Evidence: static-evidence.json retains eight fresh bounded r2 commands and every raw instruction/opcode/width, agreeing with immutable canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. Fixed Runtime is server V4.1.00/base8000/SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. The eight complete intervals contain254instructions/738B. candidate-comparison.json agrees with all parent-captured instructions and all seven table ordinals.

Only new original data contents read:1A318..1A334 exclusive,28B. No neighboring byte, opaque1A334 contents/hash,199FC payload or initialized-data/callback-table contents are read. Parent plan explicitly discloses an initial canonical-only preview of104AE during scope selection. This history is preserved; this worker does not fresh-read/reconstruct104AE or read its lookup payload. Never claim its body was never viewed by the investigation.

Nine PC pairs: seven I forms and two S forms. Thirty external4B JAL edges (26rd1/4rd0 tails), eight literal internal C.J. One readonly seven-word relative-offset table requires14 actual ADD32/SUB32 fixups. No code or firmware is executed/emulated; host parsing/compilation evidence is not hardware or OTA proof.

##10586..105C8: clearing/cancellation coordinator,21instructions/66B

Frame16, RA saved at+12. Call FEE4 with the incoming live arguments, set a0=0 and call1049A. Then read the32-bit target at ROM address40048 freshly at10598. Set (a0=2000BFB4,a1=0,a2=12), JALR a5 at105A6. No result check or target/null/ROM compatibility proof exists; “clear12 bytes” is the observed operand contract, not demonstrated ROM effects.

Next call9ACE with the live return/argument state left by the indirect operation. Set a0 to9B14 and call908E. Restore RA, form1063C in a0, restore SP and tail908E. The overall raw a0 result is inherited from this second cancellation tail if it returns. All preceding calls/possible effects are ordered prefixes, not an atomic action or a proven success. Do not initialize/rollback the untouched frame or suppress earlier calls if a later dependency cannot complete.

Three PC pairs bind stateBFB4, existing public9B14 and existing private1063C through a strong-hidden same-body alias. Original AUIPC0 for1063C must become a true relocatable reference, not retain the old+130 PC-relative immediate.

##105C8..1063C: low-byte setup and raw32 scheduling,39instructions/116B

Frame16: RA+12,old s0+8; preserve entry raw mode M in s0. Ordered prefix: D0CC,AF18,8202(a0=0),FEE4. Then ANDI a0,s0,255; store byte0 at2000BFB0, followed by low8(M) at2000BFB1; call1291C with a0=low8(M).

The remaining predicates deliberately use the original full32 M:
- If raw M!=0, call9102 with (a0=9B14,a1=1,a2=500,a3=0).
- In every case then call13B5C with a0=0. Its body remains protected/unresolved. No return-value check follows.
- If raw M is exactly6, restore saved state and tail9102 with (a0=opaque104AE,a1=1,a2=20,a3=0).
- Otherwise restore/RET, leaving the raw13B5C return in a0.

Thus M=0x100 performs low-byte mode0 setup yet takes the raw-nonzero500-unit schedule. M=0x106 performs low-byte mode6 setup but does not take the raw==6 twenty-unit tail. These are instruction-level arithmetic/control consequences, not executed cases. Do not normalize M once and use the normalized value for all later tests. There is no local boolean/success return. Preserve mandatory13B5C even though its implementation is unknown.

The two S pairs target existing stateBFB4 with addends−4 and−3, respectively. No new RAM/struct allocation or physical layout proof follows.

##12820..12864: fourteen locally initialized descriptors,29instructions/68B

Frame64 saves s0+56,s1+52,s2+48,s3+44,RA+60. Initialize s0=0,s3=1,s2=1,s1=14. Each iteration locally writes a20-byte descriptor at SP+12 using this exact order:
1. SW0 at SP+20; SB old s0 at+22.
2. Increment s0, set a0=SP+12 and ANDI s0,255.
3. SW0 at+24; SB1 at+23.
4. SW0 at+12; SW0 at+16; SW1 at+28.
5. Call188F6(a0=SP+12), then test s0!=14.

Consequently, assuming each callee returns with saved registers/SP intact, the passed descriptors have ordinal bytes0..13 at descriptor+10, byte1 at+11, word1 at+16, and zero in every other byte of the20-byte descriptor. The SW20 before overlapping SB22/SB23 must remain in order. All20 descriptor bytes are locally initialized, while SP+0..11 and+32..43 are not initialized by this function. Saved-register slots are distinct.

No physical filter-bank configuration success, descriptor struct ABI or hardware mapping is inferred. On normal loop completion, the epilogue leaves the final188F6 raw a0 unchanged; it does not synthesize14/0/success.

##128EC..1290A: full raw channel branch after prefix,12instructions/30B

Frame32 saves original a0 at+12 and RA+28; call10586 before any branch. Reload original raw a0. If exactly0, restore frame and tail12820; otherwise restore and tail16B20 with the entire original raw value unchanged. It ignores the10586 return and retains all its preceding effects. No channel normalization occurs in128EC.

##1291C..129D8: prefix before unsigned guard and seven complete cases,66instructions/188B

Frame144 saves RA+140,old s0+136 and retains entry raw mode in s0. Execute the entire ordered prefix before validating it:10586;12820;128EC(1);128EC(2). Each128EC itself invokes10586 before its tail, so the call structure contains repeated clears/cancellations; do not deduplicate them. Only at1293A test unsigned mode>6. Out-of-range values skip case setup but retain the entire completed prefix and return the raw last-prefix result already in a0.

For0..6, derive a table-entry pointer in s0 from tablebase1A318, load a signed-relative32-bit word, add the base and JR. The exact table is:
ordinal0→12950;1→1297A;2→129B8;3→129B8;4→129BE;5→129D2;6→129A4.
The two ordinal2/3 entries deliberately share a destination. Native expressions must reference actual cases minus actual table base after relocation. The common RET at12978 is not the end of this function; all later case blocks through129D6 are included.

Locally written frame areas and arguments:
- Mode0: SW0x03E90334 at SP+16; call12780(SP+16,4). Then SH1 at SP+12 and call1290A(a0=1,a1=SP+12,a2=2). Common return leaves1290A raw a0.
- Mode1: call19944(SP+16,opaque199FC,110); then12780(SP+16,110),16B48(1),16B48(2), and jump to common epilogue. The caller does not inspect the110 source bytes. Locally copied payload spans SP+16..125 only; no whole-frame zero fill exists. Return is the last16B48 raw result if all calls return.
- Modes2/3: build0x021C00A9 in a5, then SW at SP+16 and12780(SP+16,4).
- Mode6: build0x049800A9, then the same four-byte store/call.
- Mode4: form GP+120, fresh LW32 at+0 followed by LHU16 at+4; only then SW at SP+16 and SH at+20. Call12780(SP+16,6).
- Mode5: form GP+128 then use the same two fresh reads and six-byte writes/call.
The last four-byte/six-byte cases return12780 raw a0 after restoring saved state. There is no case-wide success return or mode return.

Mode0 locally writes only SP+12..13 and+16..19. Four-byte cases locally write only+16..19. Six-byte cases locally write+16..21. Mode1's declared copy operand is110, not a144-byte initialized frame. Untouched payload bytes are not initialized by this caller; unknown callees and incoming stack contents are separate questions. Preserve exact read/write order if aliases exist. No vehicle meaning is assigned to the constant words.

Capture caveat: static-evidence.GP_accesses is only the original literal "(gp)" operand scan. Its empty list does not mean no GP-derived reads. The ADDI gp+120/+128 sites129BE/129D2 and indirect LW/LHU sites129C2/129C4 above are explicit GP-derived access evidence. No absolute physical GP mapping or contents were read.

##16B20..16B48: low-byte acceptance with full raw argument,15instructions/40B

Compute v=low8(raw a0−1); reject when unsigned v>1. Accepted inputs therefore have low8(a0) in{1,2}; this includes raw257/258 and other high-bit variants. The original a0 itself is never masked or replaced.

Rejected path RET16B46 occurs without allocating a frame and returns original raw a0. Accepted path allocates32B, sets a1=SP+12,a2=2,a3=0, saves RA+28 and SH0 at SP+12, then calls16A38 with original raw a0. It restores RA/SP and returns the raw callee result. Only two payload bytes+12..13 are locally initialized; no zeroing of+14..27 is implied. Both RET sites and their branches are part of this complete function.

##16B48..16B78: exact32 channel selection and four-byte operand,18instructions/48B

Always allocate32B, save RA+28 and SW0 at SP+12 (four payload bytes). If raw a0 equals1, SH921/0x399 at SP+12; if raw a0 equals2, SH880/0x370. Otherwise retain the four zero bytes. Then call16A38 with unchanged raw a0,a1=SP+12,a2=4,a3=1; restore/RET with the callee's raw a0.

This is a full32-bit equality test, unlike16B20's low-byte predicate. Raw257 is accepted by16B20 but16B48 supplies four zero bytes while keeping a0=257. Do not share a normalized channel variable or add a rejection guard. The post-RET block16B6C and C.J16B76 are required.

##19944..199FA: exact forward byte/word/36-byte copy,54instructions/182B

Let entry destination D=a0,source S=a1,length N=a2, all raw32 operands. a0 is never modified, so normal RET returns original D. There is no stack/frame allocation, null/span/overlap/fault check, backward path, or ROM indirection.

At19944..19952, compute alignment difference ((S XOR D)&3), end E=low32(D+N), and select:
- If alignments differ or unsigned N<=3: a5=D; if unsigned E<=D, return without byte writes. Otherwise repeat LBU from current a1, increment current destination and source, SB at destination−1, and continue while current destination<E.
- If alignments match and N>3: set current destination a5=D; copy individual bytes until a5 is4-byte aligned (up to three in ordinary arithmetic). Then aligned end A=E&~3 and cutoff C=low32(A−32). Compare unsigned C<=a5 to decide whether to skip the bulk body.

The bulk body is NINE words/36bytes, not eight words/32bytes:
1. LW eight source words at offsets0,4,8,12,16,20,24,28 into t2,t0,t6,t5,t4,t3,t1,a7.
2. Advance a1 by36.
3. SW the first word at destination+0.
4. Only now LW the ninth source word at a1−4 (old source+32).
5. Store the remaining seven preloaded words at destination+4..28.
6. Advance a5 by36 and SW the ninth at a5−4 (old destination+32), then jump back to the cutoff test.

After bulk, use single LW/SW words while unsigned current destination<A, then the same LBU/SB byte tail while destination<E. Alignment congruence preserves source alignment when destination is aligned. All values/pointers/additions/comparisons remain32-bit.

Exact temporal order matters for overlapping ranges: eight words are preloaded, but the ninth load follows the first destination store. A destination/source overlap can therefore alter what the ninth load sees. This is not a memmove contract; replacing it with a host memcpy also does not establish matching overlapping/volatile/fault behavior.

The cutoff A−32 can underflow for small numeric end addresses; E can wrap on D+N. The primitive has no clamp for these raw cases and must not be globally described as a safe N-byte copy. The byte path explicitly returns for E<=D, while the aligned prefix/bulk path has different raw unsigned behavior. Under ordinary valid nonwrapping RAM operands with suitable end values, the forward bulk/tail structure is consistent with copying N bytes; physical pointers, addressability, faults and all alias behavior remain unverified. No target execution/emulation or synthetic machine run was used to establish this contract.

## Native implementation and remaining limits

Keep all30 real JAL rd bits/targets, nine HI/LO targets/addends/anchors, complete internal paths, load/store widths and order, locally initialized payload bytes, raw32/low8 differences and raw a0 returns. Shared aliases expose eight already-rebuilt bodies without code duplication, including private1063C6B. New data allocation is limited to the actual28B branch table;104AE/199FC remain undefined opaque address carriers and13B5C remains unresolved. Do not manufacture a frame producer, payload, success, timeout, clamp or hardware mapping.

Initial producer phase is R53 300files/215inputs manifest41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac; final seal must bind the actual later product copy separately. V4.1.60 equivalence, MCU/PCB/ROM/RAM/GP/stack/IRQ, final placement/image, BLE OTA acceptance and full replacement versus hybrid remain unproved. ET_REL cannot establish a flashable BIN.

## Actual independent native results

Both genuine RET/literal-table RED builds compile to1428B ET_REL and fail all eight body checks plus all seven table fixup checks. Both GREEN builds compile/link to6136B SHAee742ca68234ae21c6b41e15ef8a278df16d9a573d51b48b2ba63f0530ea3d4e, exactly the frozen parent unit. The unit has three public register-level entries,18 UND,62 relocations and only28B allocated readonly data. Nine strict HI/LO pairs plus30 R17 edges constrain192 relocation bytes; all546 other code bytes remain literal. In particular19944's entire182B is unmasked, and prefix order, raw/low-byte predicates, GP-derived read widths, locally written stack bytes and post-RET blocks are preserved.

Actual emitted table schema is seven ADD32(type35) case minus SUB32(type39) actual table-base expressions. Every ordinal/case offset and the repeated2/3→129B8 destination agrees with original raw data. This worker independently checks bytes/bindings; the peer owns the separate deep expression audit. Original literal offsets without relocations are rejected.

The independently recompiled24-component platforms match parent SHA exactly: C91396B SHA6a178c6f7c0fc51b0717bb7ecfbb127eea7e05de66151e8dcb5390e07dbe61cc; C++91516B SHAac6107ccc11ba697327ee8d808925af5b00310335298788615e4ecfdfbb034fb. All239 prior physical bodies/256 FUNC names/17 strong-hidden aliases retain literal bytes, with original413B readonly data,82 vector words/62 vector relocations and old IRQ/reset/MEPC code unchanged. New totals247 physical/272 FUNC names,51 public+25 hidden,119 UND/822 relocations,RO441=413+28.13B5C stays unresolved;104AE/199FC remain opaque operands with no allocated contents.

Nineteen of23 prior raw component objects retain their full SHA. Only feature-init, CAN-filters, scheduler-GPIO and dispatch-control containers change to expose eight same-body aliases. All old function bytes/attributes, relocations and data remain unchanged. Independent four-group alias RED/GREEN in both languages performs16 builds/links: eight RED cases reject only missing aliases; eight GREEN cases prove strong GLOBAL HIDDEN, same actual section/value/size/body and no duplicate physical function. The existing47 physical bodies/49 FUNC names across those four components are preserved, including private1063C6B.

Eight finite authored ELF mutations are rejected: lost mode-state−3 addend, raw s0 predicate changed to a0, widened channel mask, ninth copy load moved ahead of first store,36B source advance changed to32B, descriptor-bank store zeroed, duplicate ordinal3 rebound, and removed pre-guard clear-call relocation. These are host checker counterexamples, never firmware execution/emulation.

The final audit must bind actual destination copy and root-verification phase separately from the historical R53 300/215 producer. Compilation and byte equality do not prove physical addressability, copied payload contents, indirect/ROM/13B5C effects, final image placement or OTA success.


