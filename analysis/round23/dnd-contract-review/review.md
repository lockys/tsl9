# DND core port: independent contract review

Scope: read-only review of the existing host C/C++ model and saved R20/R21/R22 static evidence. No original BIN execution, emulation, network, device, BLE/CAN, or product-code changes. The vectors below are proposed host checks, not executed test results. This report is the sole new file from this review.

## Source basis

- Fixed runtime SHA-256: `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`.
- `../../twentieth-round/native-core/evidence-core.json`: all instructions of 16F4A, 17024, 17048, 170E2, 17176. Helper instructions and memory fields were checked in `evidence-helpers.json` and `contracts.json`.
- `../../twenty-first-round/scheduler/README.md`: 8FF8/9058 callback-table ABI and dispatch boundary.
- `../../twenty-second-round/{README.md,events/README.md,config-report/README.md}`: current static closure and the explicit distinction between captured bodies and executable host ports.
- Existing model: `C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/`, especially `ram_bridge`, `general_ble`, `feature`, `rom_kernel`, `native_callbacks`, `general_helpers`, `can_receive`, `rom_candidate`, and `spi_can`.

## Exact core semantics to preserve

| Entry | Observable contract and relevant instruction anchors |
|---|---|
| 17048 | Preserve raw U32 a0 and a1. Only nonzero full-word a0 reads admission byte GP+175; admission zero returns before any store or other effect (17050/54/9A/9E). Store **low8(a0)** at GP+364, then call 16F4A. If full a1!=0, call 9770 with the original full a0. Branch again on full a0, not stored byte (17056/5A/5E/62/66). |
| 17048 enabled suffix | Reload live GP+84 pointer and cfg7 low3 after interval/feedback calls. Zero exits without event2 cancellation; nonzero tails ROM88(task=live GP+365,event=2,delay=(cfg7&7)*960000) (17068..98). |
| 17048 disabled suffix | Ordered ROM92(task,event2), ROM92(fresh task,event1), 9102(13B5C,0,20,0), then 1049A. Timer return scalars are ignored, but call flow must be established. 1049A clears BFB4 before calling 908E(1049A). No event4 cancellation, cfg6 persistence write, BF0C clear, or direct BF34 rewrite belongs to this body (170AA..DE;1049A..AA). |
| 16F4A | GP+364 byte zero exits before cfg, ROM56, or timers. Initial cfg3 low4==15 permits work only if 8214(1)==0 OR (fresh cfg8 bit4 set AND GP+180!=0). Then reload cfg pointer/cfg3; low4==15 becomes 1 (16F52..78,16FD6..FEC). |
| 16F4A arithmetic | Always invoke ROM56 on the admitted path, even with jitter disabled. Let n=second cfg3 low4, replacing 15 with1. Base/modulus: n<=1:2000/1001; n=2:3000/2001; n=3..14:(n-2)*5000/5001. Reload cfg4 **after ROM56**; add unsigned q%modulus only if bit0 set. ROM88(task,event1,floor(duration*1000/625)); after it returns, reload task and ROM slot, then tail ROM88(task,event4,80). Max duration65000/ticks104000 (16F7A..D4,16FF8..17022). |
| 17024 | GP+364 zero returns. Nonzero tails ROM80(live GP+365,1); no enable store or delay argument (17028..40). |
| 170E2 | a0 incoming task is unused; a1 is retained full U32. Handle only first selected bit in priority1,2,4. Bit1: 16F4A, then fresh cfg8 low4; cap to3 only if fresh cfg3 low4==15 AND mode byte BFB1==1; call A212(value); return original mask XOR1. Bit2: disable(0,1) unless cfg4 bit4 set AND AB12 byte nonzero; still return mask XOR2 when skipped. Bit4: 13B5C(0), return mask XOR4. No selected bit returns0, even for other nonzero bits (170EA..17170). |
| 17176 | ROM72(GP+364,0,1) must establish actual byte effects before registration; missing ROM72 is not an implicit memset. ROM128 gets only newly established argument a0=170E2; do not invent a1/a2 after previous call. Store low8(raw registration return) at GP+365 without status validation. Then reload cfg6 bit0; if set, tail17048(1,0), including its admission gate (1717E..1B6). |

Live memory: config-pointer word `20004054`; admission `200040AF`; callback task `200040AE`; priority `200040B4`; gate channel1 byte `200040C2`; enable `2000416C`; task `2000416D`; AB12 observation `2000BEE0`; mode `2000BFB1`; cleanup flag `2000BFB4`. Config pointer is an initialized pointer, not a frozen config object. A callback may mutate shared SRAM; preserve exact reads across external calls.

## Integration contracts and concrete hazards

1. Keep the sole authoritative SRAM in `ta_model.memory` (`ram_bridge.h`). A DND model should hold `tf_model *memory`; do not cache independent enable/task/config state. Existing A1 authentication and eligibility remain in `gb_dispatch`; its case161 already normalizes payload byte to0/1 and sends `(a0,a1)=(boolean,1)` at `general_ble.c:506`. The raw-register DND API must additionally support values that this particular caller cannot produce.
2. `general_invoke` (`ram_bridge.c:440`) should recognize the DND entries before opaque native fallback. A dedicated typed DND request/result with RETURNED/HALT/TRANSFER fits existing SC/CR/GD patterns. A missing provider or explicit HALT must never fall back to another provider. Every ignored scalar still requires established return flow; RETURNED with unknown discarded scalar can be valid.
3. Do not carry ROM56/128 through `tf_backend.rom_status`'s `int`/`TF_UNKNOWN=-1`. U32 `FFFFFFFF` is a legitimate raw result. Preserve `value,known` separately. ROM128 only consumes low8; unknown upper bits need not prevent a known byte store. For ROM56, unknown q must HALT before event1 when jitter is enabled. If q remains unknown but the post-call cfg4 bit0 is known clear, its discarded remainder need not stop deterministic timers; missing/unknown **flow** still stops.
4. Existing `nc_run`/`ta_dispatch_native` accept only one scalar argument and intentionally describe six OTA/reset bodies. DND17048 needs two raw argument registers, and170E2 needs full a1. A dedicated entry API avoids silently losing feedback or event high bits.
5. `kernel_invoke` has the task bridge at `ram_bridge.c:655`; route RK_TASK_HANDLER target170E2 with the supplied two registers, preserving its result U32. `rk_system_process` subsequently consumes/stores the low16 event mask itself. Do not truncate inside170E2 merely because the kernel currently supplies U16 masks.
6. Existing reusable in-BIN bodies: `gh_dispatch` has81AA,908E,13B5C,93EE,9388 (`general_helpers.c:154..168`); `cr_run(CR_PULSE_BUILD=9432)` has the feedback construction; existing ROM-candidate adapter can explicitly supply72/80/88/92/128 effects under its selected profile. Call these through their typed contracts and same SRAM rather than representing known bodies as always-returned noops.
7. **Cancellation order hazard:** `tf_cancel` clears slot+4/+8 before reading GP+174 (`feature.c:64..65`), while native908E and `gh_dispatch(908E)` read task after optional ROM104, then clear words (`general_helpers.c:43..52`; also `spi_can.c:299..308`). When task is unknown this changes the HALT prefix. DND1049A should use the precise existing GH908E body or equivalent, not blindly reuse `tf_cancel`.
8. **Delivery hazard:** `feature.c:241..248` calls `unknown()` for unrecognized callbacks before the delivery hook. Merely adding1049A/13B5C in `feature_delivery` would leave a false `unknown_effects` increment. These callbacks need established routing before that fallback, and HALT/TRANSFER must propagate instead of continuing later work. Mode0 slots must still clear callback/argument before delivery, retaining mode byte.
9. Core bodies17048/16F4A/17024/17176/9770/1049A have no established boolean success result. A host result should be undefined where native a0 is incidental.170E2 and simple readers do have defined result contracts. Do not infer success from a discarded timer raw0.

## Body allocation for this round

Implement the five core bodies, 9770 selector,1049A cleanup, and the transparent RAM readers81AA/843A/8294/9EDC/AB12 plus8214 guard (or bind each to an exact existing implementation). Reuse GH908E/13B5C/93EE/9388, CR9432, and the shared9102 scheduler contract where its preserved HALT prefix matches the native order. This is sufficient for a core port that remains honest about call boundaries.

Keep ROM56, ROM72 memory effects, ROM80/88/92 scheduling, ROM104/112 allocation/free, and ROM128 registration as typed external calls unless an explicit selected candidate supplies them. These are provider contracts, not verified physical ROM behavior. A212 and its downstream modes are **known in-BIN bodies with static evidence**, but remain a typed *unported-native-body* boundary in a core-only host port until implemented; do not label them unknowable ROM. Known local E0AA/1651A/config fanout/RF bodies remain later port work. MMIO and radio effects reached via reused helpers also remain explicit provider boundaries.

## Falsifiable host vectors

All vectors use synthetic known RAM, log ordered callsite/target/arguments, and compare both values and masks. Mutating callbacks are declared test-provider effects, not claims about real concurrency. Each HALT/TRANSFER vector must assert no later request and preserve the already committed prefix.

| ID | Inputs/provider effect | Required result; implementation error rejected |
|---|---|---|
| E1 | 17048(100h,0), admission1,cfg7=1 | enable byte0, interval skips ROM56, event2 delay960000; rejects bool normalization or branch-on-stored-byte. |
| E2 | 17048(FFFFFFFFh,0), admission1,normal interval | enable byte255; takes enabled suffix; rejects signed/negative enable rejection. |
| E3 | 17048(1,FFFFFFFFh), admission0, sentinel RAM | no stores/no feedback/no timer calls; rejects feedback-before-admission. |
| E4 | 17048(0,0), admission unknown | no admission read/HALT; disable prefix proceeds if its own providers known; rejects unconditional admission read. |
| E5 | Enable path,cfg7=0, preexisting event2 synthetic timer | no event2 cancel/start request; rejects invented cleanup. |
| E6 | Disable, feedback0, empty callback table | ordered92(event2),92(event1),9102(13B5C,0,20,0) ->88(callback task,first slot bit,32),BFB4=0,908E1049A(no match returns1); no92(event4), no unrelated clears. |
| E7 | Disable, provider first92 HALT/TRANSFER | enable byte already0; no second92/schedule/BFB4 clear; propagate exact flow. |
| E8 | 17048(100h,100h), admission1,cfg7=0, feedback provider known | enable byte0 but full feedback nonzero invokes9770,which selects9432(250); rejects lowbyte-only feedback and feedback based on stored enable. |
| I1 | live enable0 with config pointer unknown | return without reading config or ROM56; rejects over-eager snapshot reads. |
| I2 | live enable1,cfg3=0 or1,cfg4 jitter1,q1000 | event1 ticks4800 then event4 ticks80. n2/q2000=>8000; n3/q5000=>16000; n14/q5000=>104000. Rejects wrong modulus/base or signed math. |
| I3 | n1,jitter1,qFFFFFFFFh | duration2619,event1 ticks4190; rejects TF_UNKNOWN sentinel collision/signed remainder. |
| I4 | jitter0,ROM56 provider absent | HALT before timers despite unused jitter; rejects silently skipping required calls. |
| I5 | ROM56 RETURNED; during call replace GP+84 with configB whose cfg4 bit0=1; configA had0 | use fresh configB bit0 with the pre-call captured n; rejects frozen pointer/config snapshot or fresh n reread after ROM56. |
| I6 | first event1 ROM88 callback changes GP+365 from7 to9 | first request task7; event4 request task9; rejects cached task across calls. |
| I7 | cfg3=15,cfg4 bit3=0,channel1=2,cfg8 bit4=0 | 8214(1)=1,interval exits before ROM56. channel1=3 instead makes gate0,permits interval n15=>1. |
| I8 | cfg3=15,gate1,cfg8 bit4=1,priority0 vs1 | priority0 exits; priority1 schedules. Rejects replacing the OR/AND gate with cfg3-only behavior. |
| I9 | ROM56 RETURNED with unknown scalar; post-call cfg4 bit0 known0 vs1 | known0 permits deterministic event1 base ticks; known1 HALTs before event1. Missing call flow always HALTs. Rejects confusing discarded data with missing call effects. |
| T1 | 170E2(mask7), enable0,cfg3=0,cfg8=9, A212 provider returns | only A212(9), result6; no disable/13B5C. Bit1 still calls A212 after interval early return. |
| T2 | masks8,9,10000001h,10000002h; enough providers | respectively result0,8,10000000h,10000000h; rejects low16 API and handling all selected bits per invocation. |
| T3 | bit1,enable0,cfg3=15,cfg8 low4=9,mode1 vs2 | A212 arg3 vs9; clamp depends on exact mode==1. cfg3!=15 with mode1 keeps9. |
| T4 | bit2,cfg4 bit4=1,AB12 byte2 | skips17048 and returns original XOR2. With bit4 clear and observation unknown, no AB12 read is required. |
| T5 | bit4,13B5C HALT/TRANSFER | no synthesized event remainder as successful return; exact flow propagates. |
| N1 | 17176, ROM72 absent | HALT before registration/task store; no inferred memset. |
| N2 | 17176, ROM72 effects enable0,ROM128 rawFFFFFFFFh,cfg6=0 | task byte255; result is not treated as unknown or registration failure. Raw12345600h stores0. |
| N3 | 17176,ROM128 callback replaces cfg pointer; new cfg6 bit0=1,admission0 | byte-zero and task store retained; fresh cfg6 triggers17048 which exits admission; no timers/feedback. |
| C1 | 1049A with matching callback1049A and old argument0;GP174 unknown | BFB4 cleared; callback/argument slot words remain intact at precise908E task-read HALT; rejects tf_cancel-order substitution. |
| C2 | 908E matching callback with old argument nonzero;free provider changes GP174 | cancellation must use newly read task after free and preserve slot mode byte; rejects cached task/extra mode clear. |
| B1 | A1 unauthenticated/eligibility refused vs authenticated+admitted | existing gb_dispatch gates remain first; only accepted route enters17048(boolean payload,1), same authoritative SRAM visible to A0 getter. |
| B2 | Kernel handler170E2 through selected candidate;DND boundary HALT | RK/ta HALT propagates with preceding task-event clear preserved; no claimed successful handler completion. |

The numerical expectations are arithmetic derivations from the saved opcodes, not a fresh firmware run. A passing host suite establishes these selected contracts only; it does not establish original-ROM equivalence, target timing, burnable firmware, CAN acknowledgement, or vehicle behavior.
