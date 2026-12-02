# R23 DND core candidate: independent source review

Reviewed candidate: `../model-root/experiments/tsl9-contract-model`. Review basis is the fixed R20 core/helper instruction evidence and the initial [contract review](review.md), not an original-target execution. Product sources were not changed by this reviewer. Only the authorized reconstructed host tests were compiled and executed; no network, emulation, device, or original BIN execution occurred.

## Result

The five isolated core bodies and transparent helper logic agree with the selected R20 instruction contracts. No wrong core branch, truncation, arithmetic, or cancellation-prefix behavior was found in the reviewed snapshot. There are **two remaining bridge integration gaps**, below. These fail closed; neither is an invented successful native operation. They must be fixed or explicitly excluded from a claim of completed scheduler/provider integration.

### F1: registered DND task is not connected to the kernel handler bridge

Location: `src/ram_bridge.c:684..692`, `kernel_invoke`.

`17176` correctly requests registration with callback170E2, and `ta_dispatch_dnd(170E2,task,events)` is implemented. However the RK_TASK_HANDLER bridge recognizes SC_TASK,8FF8,BOOT1A64,BOOT24A8, and then delegates to `external_kernel.invoke`. It has no170E2 branch. An explicit ROM128 provider that registers170E2 into the shared candidate callback table therefore still cannot get the new body through `ta_system_process` without another custom kernel adapter. The direct helper task tests do not expose this.

Concrete falsification: initialize a valid synthetic selected candidate, register170E2 through17176 with explicit ROM72/128 effects, post event8 to that task, then call `ta_system_process` with its usual non-DND kernel primitives established. The native task should return0 with no selected callback. Current built-in bridge instead stops at RK_TASK_HANDLER170E2. Use event1 with missing A212 as a second vector: the bridge should reach the real A212 boundary after the already committed kernel event clear, rather than stopping before170E2.

Suggested integration: dispatch target170E2 to `ta_dispatch_dnd` with the two supplied registers; propagate RETURNED/HALT/TRANSFER and copy the task-mask value/known fields. Keep the kernel's own low16 consume/store behavior separate from170E2's U32 formula.

### F2: ROM80 from17024 skips the existing feature/candidate provider

Location: `src/ram_bridge.c:621..629`, `helper_invoke`.

The new core callsite block first honors the typed external GH provider correctly, then has a built-in fallback for ROM88/92 only. ROM80 from17024 goes directly to HALT, even when `external_features.rom_status` or the selected candidate's existing `rc_set_event` could establish the operation. This is a conservative adapter omission, not a core17024 error: supplying a typed GH provider for80 works.

Concrete falsification: initialize runtime SRAM with enable1/task9; supply only a feature ROM provider that explicitly returns a known result for slot80; call `ta_dispatch_dnd(17024,0,0)`. Expected integrated behavior is one80(task9,event1) request and RETURNED; current fallback never calls that provider and HALTs. If this adapter remains intentionally unsupported, state the requirement for a typed GH ROM80 provider explicitly.

## Confirmed source properties

- `general_helpers.c:195..208` preserves raw U32 enable and feedback tests, while storing only low8(enable). Admission occurs before the store. Disabled calls do not read admission. Event2 delay uses live cfg7 low3 and960000; cfg7=0 adds no invented cancellation. The disable order is92(event2),fresh92(event1),9102(13B5C,0,20,0),then1049A cleanup.
- `general_helpers.c:169..187` implements the special cfg3=15 gate, second live cfg3 read, unsigned ROM56 remainder and exact duration conversion. It calls ROM56 even with jitter disabled, rereads cfg4 afterwards, and reloads the task byte before event4. Unknown discarded q is allowed when fresh jitter bit is clear; missing flow still HALTs.
- `general_helpers.c:210..242` keeps the full event word and1/2/4 priority. Bit1 still reaches A212 when enable is0; clamp requires cfg3 low4=15 AND mode==1. Bit2's AB12 read is guarded.17176 consumes only low8 registration known bits and does not treatFFFFFFFF as a status sentinel.
- `general_helpers.c:192..193` uses the exact GH908E cancellation body. Its task read remains before callback/argument clearing; the new test checks the unknown-task HALT prefix. The old `tf_cancel` order is not substituted here.
- `ram_bridge.c:443..447` routes A1's existing `(boolean,1)` call into the core and requires the established arguments. Authentication/eligibility logic in `general_ble.c` remains upstream and unchanged. The positive typed A1 path and missing-ROM56 prefix are tested.
- Typed core GH calls honor explicit provider HALT/TRANSFER without fallback. Returned `FFFFFFFF` ROM values remain separate from known masks. Legacy `feature_rom` still uses `TF_UNKNOWN=-1`; rawFFFFFFFF cannot be represented on that legacy interface, so tests/claims of arbitrary raw U32 returns must use the typed GH interface. This is not evidence that an ignored scalar implies an established call flow.
-9432 is concretely routed to existing CR_PULSE_BUILD;13B5C and908E use actual existing GH bodies. A212 is an explicit GH_NATIVE **unported in-BIN** boundary, not a claimed ROM implementation. An unknown GH entry falls to `halt`, and `ta_dispatch_dnd` rejects entries outside its five-entry whitelist. A missing external A212 does not become success.
- The runtime callback-table route recognizes1049A before generic `tf_dispatch`, preserving mode0 preclear and avoiding a false unknown increment. Callback errors propagate. The new positive callback test exercises this path.
- No native/burnable firmware conclusion follows from this host model. It retains host bookkeeping and the128KiB RAM/value-mask storage architecture; hardware build feasibility is a separate result.

## Independent executed verification

Commands, from the candidate directory: `verify-dnd-core.ps1`, then `verify-dnd-core.ps1 -Cpp`.

| Mode | Compiler contract | Observed result | Host EXE SHA-256 |
|---|---|---|---|
| C | MSVC `/TC /std:c11 /W4 /WX /Od` |14 groups,584 checks,0 failures;exit0 |`788efe2d2a30679a4880c9f825c75909b9a1ee3cadb89cf9850b31ccdb4df69f`|
| C++ | MSVC `/TP /std:c++17 /W4 /WX /Od` |14 groups,584 checks,0 failures;exit0 |`62c3c6969466d88a06d09986e89d4b27826fd19a6496dfd12da726009a084a02`|

Both stdout SHA-256: `f1a02228f21bd2a26cb5a642c9f5a1b2b13cc6bbe0318e0384fae1139853d41a`. The scripts verified their source/header/script inputs remained unchanged during each run. The older R19 red result was supplied by the main agent and was not independently rerun here. These checks establish the selected synthetic host contracts and C/C++ build compatibility only.

## Additional test blind spots

1. Add the F1/F2 bridge vectors if those integrations are included in this round's completion claim.
2. The direct mock `invoke` accepts any remaining request by default. Prefer a closed allowlist of the expected GH_ROM slots and GH_NATIVE9432/A212, failing on an unexpected target, so a new typo or accidental unported call cannot inherit an implicit RETURNED.
3. Add ROM56 provider mutation of **GP+84 pointer** to a different config object, checking that the captured n stays pre-call while cfg4 is read from the new object. Existing tests mutate cfg4 in place only. The current implementation appears correct by source.
4. Add first interval ROM88 mutation of GP+365, checking event1 uses the old task and event4 uses the new one; existing mutation coverage is only the two disable92 calls. Add feedback raw a1=100h and raw a0=FFFFFFFFh to pin the fullword contract directly. The source currently handles these correctly.
5. A1's reused9432 bridge test supplies allocation failure0. It therefore checks routing and explicit failed allocation, not the nonzero allocation/pattern-write/MMIO suffix. Treat that suffix's separate CR tests as a distinct evidence source, or add a synthetic positive allocation case if claiming this suite covers it.

## Reviewed snapshot hashes

| File | SHA-256 |
|---|---|
|`src/general_helpers.c`|`27014a6a8273ea28a8b98ddabea17e47d2db7854e9cea47b91633dc7671d8c5f`|
|`src/general_helpers.h`|`8d9f1e8fd01d51c6197cdc56c1c166c928ab35fa3ed6be17a717d83d178abb31`|
|`src/ram_bridge.c`|`17335bb087b56b48070e0c2db2749d4a110b0fbef6548fe63e6c108b26585c48`|
|`src/ram_bridge.h`|`5044f263f50403a8b8837398ea70629284a7ad56309b0408d1adaf7e8a6b622d`|
|`tests/test_dnd_core.c`|`da16c804fcdd338e09516932a0f30ce760ad8f9f25df086017beeec045bb32c6`|
|`verify-dnd-core.ps1`|`d08c285cd99b3eae76c9c23d372561aa1e8b65cb9f28ba3040e202478910f587`|
