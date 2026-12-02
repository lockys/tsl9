# R29 independent state-callback contract

The fixed Runtime BIN and canonical instructions are the authority. [evidence.json](evidence.json) records a fresh r2 comparison of150 instructions: the complete state body83, flag helper12, registration helper47 and registration caller8. Every selected addr/size/bytes/opcode/type matches the canonical JSON and actual BIN bytes; the12 observed table bytes also match fresh r2. Original images were not executed/emulated, and no network or hardware was used.

## Table evidence and its limits

At `0x19a78`, exactly the12 inspected bytes decode as little-endian words `[0x8a3c,0,0x8778]`. The caller at `[0x8a22,0x8a3c)` loads ROM-table offset420, computes a2=`0x19a78`, sets a1=0 and calls through that loaded pointer at8A34; these eight instructions do not rewrite a0. These are confirmed operands. Interpreting a0 as a task parameter relies on the surrounding event-dispatch analysis and is not a callback prototype proved by this table block alone.

The evidence does not prove the complete table is exactly12 bytes long, a vendor struct type, the function-pointer prototypes, or the meaning of each field. Word0 names the reviewed code address8A3C; word1 is zero; word2 names8778, whose body is not reviewed here. In particular, do not substitute `bt_events` for8778 without separate original-body/ABI evidence. All numeric callback identities still require real linked wrappers or proven placement before native use.

## State body and access gates

The complete function is `[0x8a3c,0x8b2e)`,83 instructions; `0x8b2e` starts the next function. State a0 is unsigned raw32. Original a1 is a source pointer saved in s0. A portable view descriptor can be captured once, but the source bytes it references must remain live.

| State | Reads/actions |
| --- | --- |
| a0<2 | Return immediately, no source or RAM access. |
| a0=2 or3 | Read source byte2. Only value6 enters the release path. |
| a0=4 | Read source byte2. Only value5 enters the assignment path. |
| Any other raw32 value | Return with no source dereference. |

Do not preflight a universal12-byte source span. A mismatching code consumes only source byte2; the release path consumes source halfword4, while assignment consumes halfword10. Raw state `0x10004` is not state4. The code patterns suggest connection/release events, but exact vendor enum names and callback ABI remain inferred.

## Assignment path: state4 /source byte2=5

The original access order is:

1. `0x8a64`: LHU slot0 handle `0x2000409e`.
2. `0x8a6a`: LHU source+10 into a0. This occurs even if both slots will be busy; do not postpone it after a slot1 check.
3. If slot0 is `0xfffe`, select0. Otherwise `0x8a72` reads slot1 handle `0x200040a2`; select1 only if that value is `0xfffe`.
4. If neither slot is free, call ROM380 at8A82 with the source handle in a0, then return its scalar. No slot store/post/247 request/flag-helper call occurs on this path.

For a selected slot i, let `T=0x2000409c+4*i`, with handle at T+2:

1. `0x8a9e`: SH the source handle to T+2.
2. `0x8aa4`: freshly LBU task at T.
3. `0x8aaa`: ROM80 with a0=task and a1=4. This is after the handle store, so any failure preserves that store.
4. `0x8ab0`: SH247 into caller-local original `sp+12`.
5. `0x8ab4`: freshly LBU task at T again, independently of the earlier task read.
6. `0x8abc`: freshly LHU handle at T+2.
7. `0x8ac2`: ROM216 with a0=the fresh handle, a1=the actual local U16 object, a2=the fresh task. The object contains247; it is not an integer native-SP guess.
8. After ROM216 returns, `0x8ac6` freshly LHU slot0 handle. If free, use flag1 and skip slot1. Otherwise `0x8ad2` freshly LHU slot1 and use flag1 if free, flag0 if both busy.
9. `0x8ae2`: call85C0 with that flag, then return the flag helper's scalar.

Do not cache task/handle values across ROM80 or cache the free-slot result across ROM216. A provider can change authoritative RAM; later original loads observe those changes. No original event-source read occurs after assignment has selected its slot.

The ROM380 instruction visibly consumes the loaded source handle in a0; a1 remains incidental source-pointer state. A one-argument semantic provider is an abstraction until the actual ROM prototype is proven. The same distinction applies to the documented prepared arguments for ROM80/216.

## Release path: state2/3 /source byte2=6

1. `0x8af4`: LHU source+4 into a5.
2. `0x8af8`: LHU slot0 handle `0x2000409e`. If equal, select0; otherwise `0x8b00` reads slot1 handle `0x200040a2`, and returns unchanged state if neither matches.
3. `0x8b14`: SH `0xfffe` to the selected T+2. Only the selected Runtime handle is cleared here.
4. `0x8b1a`: call85C0(1).
5. **After**85C0 returns, `0x8b1c` freshly LHU source+4 through the original saved source pointer.
6. `0x8b22`: call13C22 with a0=this new source halfword and a1=0.

The second source read can differ from the handle used to select the Runtime slot. Counterexample: the flag provider changes source+4 from handleA to handleB. Runtime slotA becomes free before the call; the auth-slot cleanup must use handleB afterward. Snapshotting the source bytes, retaining the first handle, or re-reading a mutated view descriptor would be wrong.

On a failed flag call, do not perform the second source read or auth cleanup. On a failed later source read, keep the Runtime-slot clear and all completed provider effects. On an auth-cleanup write failure, keep each preceding completed store; there is no rollback.

## Helper85C0 and distinct typed stack objects

The complete helper is `[0x85c0,0x85e2)`,12 instructions. It allocates32 original stack bytes, stores low8(input a0) into original `sp+15` at85C2, and calls ROM372 at85DA with prepared a0=773, a1=1, a2=the byte object's address. It returns the ROM372 scalar unchanged.

Use a real synchronous U8 object/view for this flag argument. It is distinct from the state caller's U16=247 at original `sp+12`; these have different types, stack frames, initialization sites and lifetimes. Neither should be represented by a fabricated numeric SP or by an unrelated copied integer argument. The input/pointer contract does not prove a vendor parameter name or physical ROM behavior.

## Helper13C22

The complete helper is `[0x13c22,0x13cac)`,47 instructions. It derives auth-slot base `0x2000c790`, stride4, handle at+2, auth byte+4 and mode byte+5. It contains no calls and no a0 assignment, so it returns its input scalar unchanged on every normally returned path.

The state body always calls mode a1=0. In that mode,13C36 reads slot0 handle (`0x2000c792`) and compares the full a0 against its zero-extended halfword. If it mismatches,13C96 reads slot1 (`0x2000c796`). On a match, the exact write order is:

1. `0x13ca6`: SH `0xfffe` to selected slot+2.
2. `0x13c6c`: SB0 to selected slot+4.
3. `0x13c90`: SB0 to selected slot+5.

For completeness, mode1 finds a matching handle, writes auth byte1 at13C8C then mode byte0 at13C90. Mode2 selects the first handle equal to`0xfffe`, stores input low16 handle at13C68, then auth0/mode0 at13C6C/13C90. Other mode values use the same clear-match branch as mode0. These helper facts are verified instruction contracts; only mode0 is required by this selected state path.

## Returned scalar and interpretation flow

| Path | Normally returned a0 |
| --- | --- |
| State/code gate fails, or release finds no matching Runtime slot | Original raw32 state |
| Assignment finds both Runtime slots busy | ROM380 scalar |
| Assignment selects a slot | 85C0/ROM372 scalar |
| Release selects a slot and completes cleanup | The source+4 halfword reloaded after85C0;13C22 leaves a0 unchanged |

Do not normalize returned a0 to zero or a Boolean. Preserve known masks. HALT/TRANSFER stops later reads/writes/calls and retains the established authoritative prefix; sticky-transfer behavior is a model API contract, not proof that an actual ROM routine cannot return.

## Independent tests after API delivery

Use synthetic mapped/borrowed source bytes, real typed U8/U16 argument objects and local RAM providers. Cover raw32 state gates, short-span access order, first/second free-slot assignment, busy-slot ROM380, post-mutated task/handle, ROM216-mutated free-slot checks, release's second live source read, exact auth-cleanup order, scalar forwarding and every relevant HALT/TRANSFER prefix. Compile only reconstructed source for host and RV32 checks. No physical callback-table prototype, ROM ABI, linked placement, IRQ/stack compatibility, native BIN or OTA acceptance follows from these tests.
