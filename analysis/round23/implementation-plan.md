# R23 DND Core C/C++ Port Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement task by task. The user requested implementation in the existing C11/C++17 project; this plan preserves its existing architecture.

**Goal:** Port the fixed BIN's DND core into the existing shared-RAM/provider model, connect BLE A1, and establish the real native OTA build conditions without labeling a host executable as device firmware.
**Architecture:** Extend general_helpers.c/.h as the established native helper boundary, using the same tf_model RAM and gh_backend contracts. Preserve arbitrary 32-bit arguments, partial knowledge, branch order and every known pre-HALT side effect. Integrate through ram_bridge.c; no second RAM or implicit original-device API calls.
**Tech Stack:** C11 and C++17 compiled by the existing MSVC x64 toolchain. Native RISC-V toolchain/SDK/board identity is a separate evidence requirement.
**Spec:** The user's implementation request plus R20 native-core evidence/contracts, R21 scheduler/contracts and R22 static closure.

## Global Constraints

- Fixed runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; base0x8000.
- Offline only; no original target execution/emulation, third-party API, hardware connection or flashing.
- Preserve frozen R20/R21/R22 artifacts and the prior source baseline. Work on an isolated source copy, then publish verified changed files to the authorized re-tsl9 directory.
- No invented ROM implementation, timing units, firmware signature, board identity or hardware effect.
- Final device goal needs a separate target runtime/BSP; current host masks and model objects are not a device RAM layout.

## Review Focus

- Fullword0x100 enable vs lowbyte0, admission and feedback order.
- ROM56 must be called even with jitter bit clear; provider changes RAM before later live reads.
- ROM128 value0xffffffff is a valid scalar, not the signed TF_UNKNOWN sentinel.
- Unknown task/config/provider stops with exact known SRAM prefix; no fabricated successful callee.
- Task bit priority, fullword masks and disabled interval still reaching A212.

## Task 1: DND helper behavior

- [x] Add tests/test_dnd_core.c and a C/C++ verifier; run against R19 and observe behavioral FAIL.
- [x] Extend existing gh_dispatch with a typed a0/a1 entry for16F4A/17024/17048/170E2/17176 and transparent local helpers843A/8214/8294/9EDC/AB12/1049A/9770.
- [x] Keep A212 and external ROM operations as explicit callee/provider boundaries until separately implemented.
- [x] Reuse existing pattern/receive code through typed adapters, or retain an explicit named boundary; never no-op a missing helper.
- [x] Verify exhaustive config-nibble/raw-mask domains, synthetic side effects, failure prefixes and transfer propagation in C11/C++17.

## Task 2: BLE bridge integration

- [x] Add A1 typed dispatch into the modeled helper core, without booleanizing generic raw helper calls.
- [x] Expose explicit synthetic DND task dispatch; no autonomous clock or physical scheduler.
- [x] Test real BLE selector/admission and common shared-RAM state through the bridge, including missing downstream providers.
- [x] Run existing helper/general-BLE/gate/runtime bridge tests appropriate to modified paths.

## Task 3: Native firmware readiness and delivery

- [x] Independently inventory startup/vector/ROM ABI/OTA layout and the existing compiler environment.
- [x] Record exact missing MCU/CAN/SDK/BSP/IRQ/ROM and backup/recovery requirements before claiming an original-hardware BIN.
- [x] Save native target design decisions and safe acceptance gates; do not emit a misleading .bin from MSVC or pack host bytes into an OTA container.
- [x] Independent source/evidence review; publish only hash-verified code/docs and test receipts to re-tsl9.

## Open native-goal work

- [ ] Port the still-explicit A212 downstream body and remaining required runtime chains.
- [ ] Obtain exact board/MCU identity and the user's hybrid-versus-full-runtime decision.
- [ ] Establish target BSP/ROM/IRQ/linker/startup/image acceptance; produce and validate a native linked ELF/BIN.
- [ ] Separately authorized recoverable hardware/OTA acceptance; no such test performed in R23.
