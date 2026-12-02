# R23 DND core review resolution

**Re-grade: PASS for the bounded reconstructed host core and its declared bridge paths. F1 and F2 are resolved.** The original [source review](final-source-review.md) and [contract report](review.md) are preserved as history. This resolution adds no product-code changes.

## Findings closed

**F1 — registered170E2 task bridge:** `ram_bridge.c:687` now routes RK_TASK_HANDLER170E2 through `ta_dispatch_dnd` using both supplied registers. It preserves RETURNED/HALT/TRANSFER and the returned value/known fields. `registered_task_reaches_kernel` registers the callback through17176, the explicit ROM128 test provider calls the actual reconstructed `rc_task_register`, and events pass through `rc_set_event` and `ta_system_process`/`rk_system_process`. The event2 observation-gate case returns successfully. The separate event1 case reaches A212 at17128, HALTs because its provider is absent, and verifies that the kernel's preceding event clear remains committed. This is a concrete reconstructed-host integration, not a direct-only helper test or original ROM execution.

**F2 — ROM80 fallback:** `ram_bridge.c:625` now includes ROM80 with two arguments alongside the existing ROM88/92 fallback. `bridge_post_event_uses_existing_provider` establishes the legacy feature provider, invokes17024, and checks exactly one80(task9,event1,ticks0) request with RETURNED. Typed GH provider precedence is unchanged; an explicit typed HALT is still not replaced by fallback.

The preserved main-agent RED artifact `../dnd-integration-red.json` records17 groups/598 checks/5 failures at these bridge paths before the production fix. I inspected that artifact and its failure examples; I did not rerun the old code. The current independent GREEN runs below are newly executed evidence.

## Additional review points verified

- The direct test mock now permits only declared ROM slots and native9432/A212 boundaries. An undeclared native entry explicitly HALTs without a provider call.
- New mutation tests distinguish the task byte used for event1 from the byte reloaded for event4. Another test swaps GP+84 during ROM56 and checks captured pre-call n with fresh post-call cfg4; unknown q is correctly irrelevant when fresh jitter is clear. Partial known masks for the consumed config bits are exercised.
- Unknown discarded timer scalars may return with known0 while call flow is established. ROM128 still acceptsFFFFFFFF and low8-only known data. A212 remains an explicitly unported **in-BIN** native body; absent provider does not produce success, including through the real reconstructed kernel route.
- Core/general-helper and public header hashes match the prior reviewed snapshot. The reviewed production correction is in the bridge, and the new behavior tests remain separate from product sources.

## Independent verification

Executed from `../model-root/experiments/tsl9-contract-model`:

| Command | Result | Host test EXE SHA-256 |
|---|---|---|
|`verify-dnd-core.ps1`|19 groups,607 checks,0 failures;exit0|`0230479de8f9bcf1c399b945acfd8a7163bc3833071d8398cf51245af1c6aece`|
|`verify-dnd-core.ps1 -Cpp`|19 groups,607 checks,0 failures;exit0|`15335f74d3e58a5c0d7198a75a132dddd43f376e9c73fd15b997e9616eb75af7`|

Compiler: MSVC14.44.35207, C11/C++17 respectively, `/W4 /WX /Od`. Compiler SHA-256: `88c8344236a27a6e727e0a8edc49aaa2690bdc7a9464b9d18cc7abe70a9f1c0d`. Both stdout hashes: `ca599b0273c85f2580918fcef874dbd0457ea1fa0ddf647bd3e9cae7f28a4c8c`. The verification script's source/header/script guards passed, and the six reviewed files were hashed before and after these runs with no changes. Exact snapshot and execution evidence is saved in [final-resolution.json](final-resolution.json).

The main agent reports passing system-bridge/coupled/gate suites; they were not rerun or independently credited by this resolution because only the updated DND suites were requested here. No original BIN, emulator, network, hardware, or physical transport was executed. No target BIN was produced. The model remains a host contract model, and this PASS is not a claim that it is burnable on the original hardware, that all known in-BIN dependencies have been ported, or that physical DND/vehicle behavior has been verified.
