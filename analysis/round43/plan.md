# R43 RF queue / scheduler Implementation Plan

> For agentic workers: use the existing offline native reconstruction workflow; REA Step 6 independent scopes below are review tasks, not permission to broaden target execution.

**Goal:** Advance the original C/C++ firmware goal by implementing the full RF queue initializer/event/producer dependency cohort and shared scheduler cancellation, with real relocations and preserved prior native bodies. A flashable BIN remains unproven.
**Architecture:** Add target_rf_queue.c/.h and a focused unit verifier; keep original register/ROM/GP/stack ordering using established RV32 inline assembly. One hidden strong alias shares the existing 9102 register body; no duplicate or dummy body.
**Tech stack:** Clang18 / LLD RV32IMAC_Zicsr ILP32, C11/C++17, static ELF32 parsing and fresh raw r2 disassembly only.
**Spec:** R42 native-target-status and the eleven canonical fixed-runtime ranges below.

## Fixed scope and boundaries

- Product: C:/Users/locky/Documents/projects/re-tsl9; working stage: forty-third-round/model-root. Current product R42 manifest 06c2b17e2e93ecc2a65dafeda4a39943407f079472aac02bfc52d9db1d0d69ba, 244 files / 181 model inputs.
- Runtime SHA 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; BOOT SHA 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb.
- Eleven complete ranges: 908E..9102; 1743A..17474; 17474..174CC; 174CC..17650; 17650..176CC; 176CC..1771C; 1771C..1775E; 1775E..177D0; 17966..17998; 17998..179CA; 179CA..17A22. Right endpoints excluded. Total 434 instructions / 1222 bytes, subject to fresh raw confirmation.
- R42 prose location correction: upstream function starts 17474 and actual transmit JAL is 17498. 17496 is not this function entry. Preserve old sealed evidence unchanged.
- Data: scheduler slots share existing UND; new RF queue base and referenced lookup table remain explicit layout/data UND unless independently proven and deliberately implemented. Never guess struct/allocation/table bounds.
- 1730E uses existing actual module. C612 remains opaque; do not pretend portable model is a native callee. Existing 9102 gets one hidden same-body alias and explicit alias tests.
- No network, original/rebuilt-target execution/emulation, hardware, Flash, BLE/CAN/UART. No identity/UID/VIN processing, secret constants 13EFC/13F00, dispatcher13E6A, 19736/18CAA,935C/9312/9298,87C4/85E2 bodies.
- No final link or boot/ROM/physical/OTA claim. Keep original full/hybrid question unresolved.

## Review focus

Fresh ROM/table reads across calls; original stack partial initialization/overreads; callback pointer lifetime; raw event argument widths; signed REM and modulo behavior; queue count/index wrap; descriptor/copy length units conditional on retained SDK; exact I/S relocation encodings; post-RET tails; aliases visibility/body identity; original data sources and missing bounds.

## Tasks

- [ ] Freeze 244-product baseline and eight overwritten-file backups; copy stage exactly.
- [ ] Independently confirm all eleven raw/canonical boundaries, incoming/outgoing edges and 21 PC pairs; resolve types/addends/register masks before coding.
- [ ] Write failing C/C++ native equality tests and save actual RED outputs/source snapshots.
- [ ] Implement complete authored C/C++ cohort and one real hidden alias; compile and verify both unit modes.
- [ ] Extend platform and alias verifier; run scoped missing-alias RED/GREEN if needed; retain actual outputs.
- [ ] Independently audit init/scheduler versus queue/producer scopes; then fresh whole-platform old-body/raw-object/vector/readonly preservation.
- [ ] Write observed/inferred/unknown ledger, current status, root docs and corrected upstream location. Preserve old sealed packages.
- [ ] Generate exact product manifest, guarded copy to requested path, run actual destination checks, seal evidence, guarded analysis/receipt delivery and final read-only audit.

## Independent ownership

- independent-queue-init: 908E,1743A,17474,17966,17998,179CA plus existing9102 alias and source/ROM/data contracts. Deep own six bodies; peer queue bodies metadata only.
- independent-queue-flow: 174CC,17650,176CC,1771C,1775E and lookup/queue PC pairs plus caller/data/stack hazards. Deep own five bodies; peer init bodies metadata only.
- Parent owns production C/H/verifiers/manifest/publication; workers may only author their distinct R43 evidence directories. No product edits, installs or target execution.
