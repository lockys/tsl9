# Independent native audit — R20

The independent derivation was frozen before opening the R20 native author or APK mapping reports. `expected-facts.md` SHA-256 is `926f8886be884b44fbaae7717181370fbf8325eaf99f5f32a6839426156f47fc`. The independent extractor freshly decoded 353 records over 15 explicit ranges; every address, instruction length, byte string and opcode matched the pinned canonical listing, and every selected instruction's bytes matched the raw runtime. The finite arithmetic audit contains 96 rows and nine counterexamples. These checks establish selected static facts, not execution or equivalence of an implementation.

## Confirmed observations

| Question | Independent finding | Native evidence |
|---|---|---|
| Full-width input or byte ABI? | The function retains full entry a0/a1; only the state store narrows a0. A1's specific caller first uses SNEZ and sets a1=1. | 17050..17066; 14704..1470E |
| Enable admission? | Nonzero full input must pass the byte getter at gp+175; zero bypasses it. | 17054; 1709A..1709E; 81AA |
| Feedback request? | Full entry a1 controls calling 9770 with full original a0; 9770 selects 2 or 250 before 9432. | 1705E..17062; 9770..977A |
| Periodic interval? | Exact unsigned remainder/base alternatives and final division are frozen in F02. ROM +56 is called even when random-enable bit 0 is clear, after eligibility passes. | 16F7A..16FBC; 16FF8..17022 |
| Special mode gate? | Initial mode 15 adds a conditional channel/config[8].bit4/priority gate. A zero channel gate proceeds; a nonzero channel gate requires the other two. | 16F60..16F78; 16FD6..16FEC; 8214..823C; 9EDC |
| Event priority? | Bits 1, 2 and 4 are selected in that order. A handled branch XORs its bit from the full event word; an unhandled-only event returns zero. | 170EA..17174 |
| Scheduler arguments? | Task IDs are byte loads; event 2 delay is `(config[7]&7)*960000`. The interval path posts argument sets for event 1 and event 4 with a second task/provider reload. | 17068..17098; 16FAC..16FD4 |
| Task registration width? | ROM +128 receives callback 170E2; its result is narrowed by SB into gp+365. | 1718C..1719A |
| State getter/report byte? | Getter 843A loads the complete gp+364 byte. The native reporter stores the whole value into sp+39, then ORs other flags. Its payload pointer is sp+20, length 76 and command 160, so the local payload offset is 19. | 843A..843E; 132BE..13312; 1318A..1319A; 133AC..133BC |
| Shared config aliases? | ROM +76 gets config/input+24/16 arguments, covering the fields used here if it is the inferred copy service. Direct stores also replace/clear config[4] bit 3, which gates 8214. | 14138..1415C; 152DA..15302; 14A1E..14A34 |

## Arithmetic counterexamples and implications

`entry a0=0x100` with admission getter nonzero stores state byte zero but continues along the outer nonzero-input path. Its optional feedback selector sees nonzero, while nested 16F4A immediately sees the stored zero and returns. This disproves replacing the complete helper with `bool(stored_byte)` logic. It does not make that vector reachable through the Boolean-normalizing A1 caller.

For mode 1 and ROM +56 return 1001, the enabled-random remainder is zero, because the divisor is 1001. Mode 2 uses 2001; mode 3 and above use 5001. `0xFFFFFFFF` is treated as unsigned by REMU. All 96 declared mode/flag/random-return rows remain below a 32-bit product overflow. Event input 7 returns 6 after selecting bit 0; input 6 returns 4 after selecting bit 1; input 0x80 returns zero. A synthetic ROM +128 return 0x1234 is stored/passed later as 0x34.

## Observations, inferences and unknowns

The raw pointer calls and their arguments are observed. Names such as start timer, stop timer, register task, memset, memcpy, buzzer or do-not-disturb are semantic interpretations requiring additional authority. In particular, frozen F04's phrase "initializes one byte using ROM +72" means the observed call `(gp+364,0,1)`; no provider body or actual memory effect was executed or established here. This precision note does not change the frozen assembly facts.

The core's local branch destinations are covered by the recorded bytes. ROM providers and selected downstream behavior remain open; a locally complete function body does not close a complete feature. Calls can alter task/config values, so loads separated by a provider call cannot be silently collapsed into one stable snapshot. Physical timing, alarm output, AP effects, safety behavior, and variant compatibility remain unverified.

APK wording is separate evidence. A label such as 免打扰/勿擾 can identify how a switch is presented, and A1 plus native state can link the command and report field. That does not establish which real alerts are disabled. AP auxiliary state, vehicle AP state and AP recovery must retain their separately sourced command/bit mappings.

## Candidate comparison

The native author's `contracts.json`, `callgraph.json` and three evidence groups, plus the APK mapper's evidence/report, were opened after the freeze. The comparison found no byte discrepancy or semantic contradiction in frozen F01–F05. All 501 native candidate instruction records match the canonical listing; 500 have a fresh r2 overlap in this independent review. The remaining record is the caller-window jump at 14712, which matches the canonical listing and original bytes through the author's evidence. The original blind derivation used 353 fresh rows; 222 further rows were freshly decoded after seeing the candidate, and are clearly separated in `comparison-supplemental-rows.json`.

The additional rows confirm 9102's specialized `(13B5C,0,20,0)` request: if an existing/free slot is selected, the low-word multiply and unsigned division produce 32 and ROM +88 receives callback-task byte gp+174, the selected mask and 32. If no slot is available the wrapper returns 1. The outer 17048 ignores that result. The feedback selector's values 2 and 250 produce the author's stated halfword data layouts only if 93EE returns a nonzero pointer; a zero return exits before those stores and the 9388 tail call. Allocator 93EE and consumer 9388 remain outside this review's semantic closure. Event bit 0 still calls A212 after 16F4A even when that interval helper exits early on a zero getter.

The APK evidence comparison independently re-read eight source identities and byte-verified all 21 selected excerpts. Its 26 native rows agree with the canonical data and the overlapping fresh rows. The updater's 免打扰 label and the home-page AP辅助状态 switch share A1/on bit 0 for the stated hardware group; the APK report correctly keeps vehicle AP observation and AP recovery separate. This is a packaged-label/format correlation, not an independent observation of any physical effect or proof that a particular user's device belongs to that hardware variant.

One report precision correction was requested and addressed: the native README now explicitly conditions the feedback stores and 9388 tail on the nonzero 93EE return; the structured contracts already contained this condition. This was a wording gap, not a native contract contradiction.

`comparison.json` records exact candidate hashes, input/tool hashes before and after the comparison, nine checklist outcomes, zero mismatches and the remaining unknowns. These are bounded static agreements; no target or hardware was run, emulated, contacted or flashed.

## Read-only tooling correction

The final `verify_independent.py` and `compare_candidates.py` default to `--verify`, which freshly recomputes and compares saved evidence without writing. `--emit` emits only a JSON artifact bundle to stdout. The comparison ignores only the newly computed top-level UTC field; existing timestamps, the independent freeze receipt and all other saved fields remain unchanged. Persistent report authoring uses native `apply_patch`. This correction changes tooling only; the saved observations and semantic findings remain the same.
