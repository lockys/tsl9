# R55 provisional canonical-only service/event contracts

This document began as canonical-only scope/behavior classification. Its initial source was the existing canonical file SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8 and the bounded current C source for the already-rebuilt1950C body. After the parent froze the seven scopes and sources, fresh-static-evidence.json added seven exact r2/raw/canonical checks and the unit/alias/platform receipts added compile-only native proof. The earlier candidate receipts retain their original canonical-only phase. No target execution/emulation, network or hardware has occurred in either phase.

candidate-evidence.json preserves the initial approved windows and four full bodies. helpers-extended-evidence.json preserves the separately authorized10C16..10CFE and133FA..134A0 windows. classification-evidence.json extracts seven complete functions,352instructions/992B,22 PC-relative address formations and12 direct calls. All their internal direct/conditional targets remain inside each complete body. Encoded-byte hashes are hashes of canonical records, not a new original-BIN verification.

The parent's finalized seven-function plan/spec agrees with this worker's retained canonical bodies and the parent's retained fresh records at every address, width, encoded byte and opcode. plan-reconciliation.json records that initial comparison, all12 rd1 JALs,22 pairs,56 expected relocations and9 undefined symbols. The subsequent fresh-static-evidence.json independently confirms those same seven original ranges without downstream/data reads. Old R39/R41 metadata establishes the numeric origins below without new data-content reads.

## Boundaries and coverage

| Entry | Complete half-open body | Instructions / bytes | Current role from instructions |
| --- | --- | --- | --- |
|10C16|10C16..10C48|16 /50|three ordered halfword sentinel tests, returns0..3|
|10C48|10C48..10CFE|65 /182|state/table eligibility checks and ROM event-like tails|
|111D2|111D2..112BE|83 /236|service state and42-record selector with opaque action|
|112BE|112BE..1135E|55 /160|one-event-at-a-time mask dispatcher|
|133FA|133FA..13474|40 /122|stateful configuration predicate plus scheduling side effect|
|13AF0|13AF0..13B5C|44 /108|allocate/header/copy/schedule/release wrapper|
|196B0|196B0..19736|49 /134|event dispatcher with RTC startup and ROM calls|

10CFE and13474 start separate adjacent prologues; their partial instructions were only within the approved exploratory windows and are not asserted part of the helpers above. The first133FA..1343A window ended inside canonical instruction13438..1343C. The initial retained capture excludes that crossing opcode/bytes and records only its address/width; this is a window-boundary issue, not a canonical gap. The subsequent authorized extension covers that instruction and confirms the actual helper end13474.

The15378..153B0 window is incomplete: branches reach153BC and1553A, and no RET appears inside the retained window. Its full end/domain effects are not determined by this worker's coverage. This is an unresolved coverage fact, not a safety prohibition or proof it cannot be reconstructed. No unapproved continuation,13CC8 body,13156 body, protected body, earlier106EC..109DC candidate, data table or payload contents is inspected.

## Numeric state references and role limits

- Existing service-state12 origin2000BFC4: fields+0 task-like byte,+1 flag,+4 word/source address,+10 selector,+11 flag.
- Existing service-state24 origin2000BFD0: fields+0 task-like byte,+12 flag,+13 flag.
- Three connection-state halfwords:2000BFE8+2,+14,+26.
- Existing configuration-record origin2000C790: fields+0,+2,+4,+5,+6,+8,+9.
- GP+88 and GP+92 are pointer locations used to walk records; GP+388 is a task-like byte. Physical GP/layout and any contents remain unverified.

These are numeric address/width/access relationships only, not invented structs, allocations or physical ABI. “Task/event/delay” is shorthand for observed ROM arguments in an event-processing context; ROM prototype/provider, time units and actual effects remain unknown. Every ROM slot is freshly loaded at the original call/tail site. Saved-register/SP preservation across opaque calls is a required ABI assumption, not hardware evidence.

##112BE..1135E: one-bit event mask processing

Let incoming a1=M (raw32 mask), a0=T (raw task-like operand). Frame16 saves old s0 at+8, RA+12, old s1+4; bytes0..3 are not initialized by this function. Save M in s0.

Only the first matching branch executes, with priority2→1→16→8→4:
- Mask0x2:111D2(a0=1), then SB0 at2000BFCF, return M XOR2.
- Mask0x1:111D2(a0=0), return M XOR1.
- Mask0x10:13AF0(a0=2000BFC8,a1=7), return M XOR16.
- Mask0x8: retain original T in s1;13AF0(a0=2000BFC8,a1=6); fresh ROM40058 with (a0=T,a1=4,a2=2); return M XOR8.
- Mask0x4: SB0 at2000BFC5 followed by SB0 at2000BFCF; return incoming a1 XOR4. This path reaches no earlier call, so a1 is still the original M.
- No recognized bit: return0.

All claimed XOR bits are known set on their path. Unknown bits are retained alongside an identified event; an input containing only unrecognized bits returns0. No implicit16-bit mask truncation exists. In the bit8 path T is retained as the full incoming register value, unlike other paths that freshly load a task-like byte from state. No helper/ROM result controls whether the selected event bit is removed. The return is not proof an operation succeeded.

##111D2..112BE: raw selector, fresh table state and tails

Let incoming raw a0=S. Form B=2000BFC4 and load word[B+4] at111DA. If zero, RET112BC without allocating a frame or changing a0; raw S is returned.

Otherwise frame32 contains eight saved-register words: old s2+16,s0+24,s1+20,RA+28,s3+12,s4+8,s5+4,s6+0. Preserve B in s2,S in s1 and read byte[B+1].

If that byte is zero:
- Walk offsets0,6,...246,42 entries total. Each iteration freshly loads the pointer at GP+88 and word[B+4]. Form record pointer with raw32 addition; LHU record+4 then LHU record+2, combine (upper<<16)|lower, compare against the fresh word.
- On match with raw S==1, call15378(a0=255), then advance to the next entry. Do not treat every nonzero S as this sentinel path.
- On match with S!=1, freshly read byte[B+10]; if zero, LBU record+0 into a0, otherwise LBU record+1. Call opaque15378. Then freshly load ROM40058 and byte[B+0], invoking ROM with (a0=that byte,a1=16,a2=160).
- Nonmatches merely advance; stop when offset reaches252.

There is no pointer/span/alignment/null validation, snapshot of mutable records or vehicle meaning inferred. Pointer and selector word reloads cannot be hoisted across the opaque calls. On normal loop completion the epilogue preserves live a0: original S if no action changed it, the last15378 result on the S==1 action path, or the last ROM40058 result on other action paths.

If byte[B+1] was nonzero, first SB0 at B+1 and SB0 at2000BFDC. Call10C48 with the current live arguments. If saved raw S!=0, restore/return its raw result. If S==0, restore saved state, freshly load ROM40058 and byte[B+0], set (a0=byte[B+0],a1=8,a2=32), restore SP and JR the loaded target. The eventual result is the tail callee's raw result. Prefix stores/calls are not rolled back if later dependencies do not complete.

##10C16..10C48: ordered sentinel prefix length

Freshly LHU2000BFEA; if equal0xFFFE return0. Otherwise freshly LHU2000BFF6; if equal0xFFFE return1. Otherwise freshly LHU2000C002; return2 if equal0xFFFE, otherwise3.

These are stateBFE8 addends2,14,26. It is the position of the first sentinel in this fixed order, not the total number of arbitrary occupied slots when holes exist. No writes/calls occur. The source instructions establish an exact0..3 result on ordinary reads, but no runtime contents, connection ABI or physical slot validity is assumed.

##10C48..10CFE: two frame disciplines and live ROM results

Important address distinction: entry10C48 clears byte2000BFDD (BFD0+13), then freshly reads byte2000BFDC (BFD0+12). Both event-like tails load the task-like byte from2000BFD0, not BFC4.

If BFDC is nonzero, go directly to the no-frame tail described below. Otherwise load the pointer at GP+88 once, derive end=pointer+252 modulo32, and scan42 records at stride6. For each, LHU+4 and LHU+2 combine to a32-bit word. The first nonzero word also goes to that no-frame tail.

If all42 words are zero, allocate frame32 and save RA+28,s0+24,s1+20,s2+16,s3+12. Bytes0..11 are not initialized locally. Call10C16:
- Unsigned result>2: restore/RET with that raw result (the complete helper's normal such result is3).
- Result<=2: use offsets0,43,86. Each iteration freshly loads the pointer at GP+92 and ROM slot40040, then calls with (a0=pointer+offset+3,a1=0,a2=6).
- If a ROM result is zero, restore frame and tail fresh ROM40058(a0=U8[BFD0],a1=2,a2=16).
- If all three results are nonzero, restore/RET with the final raw ROM result.

Do not infer a memcmp/memory predicate prototype for40040 merely from its slot or a1=0 operand. No record contents are read during this analysis. Mutable GP+92 pointer and ROM target loads remain fresh per iteration.

The no-frame tail at10CE8 freshly loads ROM40058, sets (a0=U8[BFD0],a1=2,a2=16) and jumps to JR t1 at10CE6. It deliberately skips10CE4 SP+=32. The framed tail restores SP before reaching the same JR. Reconstructing a single unconditional epilogue would corrupt the early no-frame paths.

##133FA..13474: stateful predicate, not a pure boolean read

Use C=2000C790. The first condition group reads U16[C+2]!=0xFFFE, then U8[C+5]!=0, then U8[C+4]!=0, in short-circuit order. If all true, take the active path. Otherwise examine U16[C+6]!=0xFFFE, then U8[C+9]!=0, then U8[C+8]!=0. If this second group fails, return0.

On an active group, allocate frame16, save RA+12, SB1 to C+0 BEFORE the direct call, then9102(a0=opaque13156,a1=0,a2=300,a3=0). Ignore its result and force a0=1 before restoring/RET. No other predicate fields are initialized/changed locally and no guard prevents a repeated active scheduling attempt.

13156 is an address operand for a scheduler-like call only; its contents/type/ABI/effects are not inspected. The function is fully covered and suitable for a faithful local port with honest dependencies, but a pure-BLE domain/effect claim does not follow from its Boolean return. Its write and scheduling side effect must not be optimized away.

##13AF0..13B5C: allocation/header/copy and exact result branches

Incoming a0=P (source address), a1=N (raw32 length). Frame32 saves old s1+20,s2+16,RA+28,s0+24 and N+12; bytes0..11 are not initialized by this function.

Fresh ROM40070 receives a0=low32(N+1). If it returns0, restore/return0. No overflow/span/null/provider guard is present.

For nonzero returned Q:
1. Preserve Q in s0 and P in s2. Restore N into a2; a1=P. SB low8(N) at Q BEFORE the next call.
2. Fresh ROM4004C(a0=low32(Q+1),a1=P,a2=N). Do not invent copy completion, overlap behavior or initialized source contents.
3. Call133FA. Choose a2=100 if its result is nonzero, otherwise10.
4.9102(a0=opaque13CC8,a1=0,a2=chosen delay,a3=Q).

If scheduler a0==0, restore/RET0 and make no local release call. If scheduler a0!=0, set a0=Q, restore the caller's saved state, freshly load ROM40068 into t1, restore SP and JR t1. The overall result then inherits that tail callee's raw result; it does not locally preserve/return the nonzero scheduler status.

Allocation-like/release-like names are only operand interpretations without a proved ROM ABI. Do not reverse the branches using a presumed status convention or assert buffer ownership transfer. For N=0xFFFFFFFF the allocation operand wraps to0 while the header is255 and copy length remains0xFFFFFFFF if Q is nonzero. This is a raw arithmetic boundary, not a tested exploit or execution. Header/write/copy/133FA's side effects are ordered prefixes even if a later call fails to return.13CC8 remains opaque; neither it nor any downstream packet/identity code is examined.

##196B0..19736: RTC-associated event masks with live argument surprises

Let incoming a1=M raw32 and a0=T. Frame16 saves old s0+8,RA+12,s1+4; save M in s0. Only one branch is handled, priority bit15→bit0→bit13→bit14:
- Bit15 is tested by sign-extending low16 (SLLI16/SRAI16), not by the sign of full M. Fresh ROM4006C receives the incoming live a0=T. If its result R is nonzero, fresh ROM40068 is called with a0=R. Ignore both results and return M XOR0x8000.
- If bit0 is set, return M XOR1, without those ROM actions.
- If bit13 is set, fresh ROM401EC is called. At this point a0 has already been set to M XOR1 at196E4 even though bit0 was absent; it is not the original T. Then call the already-rebuilt1950C wrapper. Fresh ROM40058 receives (a0=U8[GP+388],a1=0x2000,a2=192000). Return M XOR0x2000.
- If bit14 is set, fresh ROM40058 receives (a0=U8[GP+388],a1=0x4000,a2=1600), then return M XOR0x4000.
- With no recognized bit, return0.

Input high bits are not globally truncated; recognized-event returns preserve all other raw bits through XOR. For example full bit31 alone does not select the bit15 branch. As with112BE, clearing a handled bit is not proof ROM operations succeeded.

The source for1950C..19512 is already a stable private6-byte function: LI a0,3 then4B JAL rd0 to the existing18FEE native symbol. It can be shared by one strong-hidden same-body alias without cloning code; a new original scope is unnecessary. Physical RTC behavior/provider and time units remain unknown.

## Cohort suitability and unresolved work

The seven complete functions above passed subsequent fresh-original/native equivalence review after the parent fixed plan/spec/API.10C16/10C48 close their explicit mutual helper coverage;133FA also has complete bounds but carries a configuration write and opaque13156 scheduling dependency.111D2 still invokes15378, whose coverage is incomplete here.13AF0 carries opaque13CC8; all ROM targets and underlying physical ABI remain unproved.

This classification records completion/unknowns rather than a safety ban. It does not assert that every opaque dependency is purely BLE/RTC or that any is unsafe. No new data content read or earlier106EC..109DC inspection was required to preserve these caller-level contracts. Source-freeze and actual-product-copy authorization were received; the final audit separately records the actual product phase and file identities.

