# R25 Freestanding DND Core Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans task by task. REA Step6 independently reviews contracts and current code.

**Goal:** Move the original five DND core entry bodies out of host tf_model into the same freestanding C source as actions, preserving the ultimate original-hardware OTA BIN goal.
**Architecture:** Extend dnd_actions.c/.h with da_run_pair(machine,entry,a0,a1,out); da_run remains a1=0. Internally resolve16F4A/A212 and cleanup paths. Existing GH adapter supplies only RAM/ROM/scheduling plus explicitly unported native9432/13B5C primitives; remove duplicate host core algorithms.
**Tech Stack:** C11/C++17 host, MSVC and existing NDK LLVM RV32 objects.
**Spec:** Fixed Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; R20 core, R21 scheduler, R23/R24 evidence. Baseline121 files are frozen before modification.

## Constraints

Offline only. No original code execution/emulation, network, hardware, flashing or new dependencies. Preserve R20–24 archives. No board/ROM identity, linker/startup/IRQ or OTA acceptance claims. Hardware identity and hybrid/full-native choice remain unanswered; this reusable module commits to neither image strategy.

## Review focus

- Full raw32 enable/feedback and mask priority versus byte storage; no Boolean collapse.
- ROM56 always called when reachable, but unknown q tolerated if fresh jitterbit0 clear.
- Live task/config reloads after callback mutations and partial consumed masks.
- ROM128 FFFFFFFF and low8-known return; cleanup's free/task/store/cancel order.
- Internal B57E→16F4A→ROM and170E2→A212 failures preserve exact inner location and prior side effects.

## Tasks

- [x] Add standalone core backend tests; compiled behavioral RED against R24.
- [x] Add core5/query/feedback/clear/cancel source to freestanding module and typed pair entry.
- [x] Replace host core copies with adapter, retaining return/transfer/boundary behavior.
- [x] Verify direct standalone C/C++, existing core/actions and affected bridge suites; independent current-source review.
- [x] Compile full core+actions in RV32 C/C++ and inspect ET_REL, exports, dependencies and memory sections.
- [ ] Publish hash-guarded source, backups and exact test receipts to re-tsl9; verify destination entry scripts.

Native linked firmware, actual BSP/ROM/IRQ/BLE/Flash/CAN runtime and device OTA acceptance remain required for the full objective.


## Delivery snapshot

Code/review/host/compiler gates and actual destination program builds have passed. This plan is frozen before analysis-package copy; final delivery is proved by the sibling analysis/round25-delivery.json receipt. The persistent full native-BIN goal remains active.
