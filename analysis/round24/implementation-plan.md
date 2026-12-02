# R24 DND Actions and Freestanding C Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans task by task. REA Step6 requests an independent contract reviewer; that reviewer does not edit production.

**Goal:** Port the actual A212/A128 downstream into shared C/C++ source that can also compile without the host model for RV32, preserving the original native-firmware/OTA goal.
**Architecture:** A small freestanding dnd_actions.c/.h owns the fixed BIN's ordered logic and uses explicit RAM, ROM and scheduling callbacks. A general_helpers.c adapter maps those callbacks to existing shared tf_model RAM. The host core always executes reconstructed A212 internally; only declared RAM/ROM/scheduling primitives remain external. No implicit hardware IO, native BSP or invented board identity.
**Tech Stack:** C11/C++17, MSVC host tests and existing NDK LLVM RV32 objects.
**Spec:** Fixed runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; R21 producers/native-evidence and R22 closure, independently checked. R23 program is the immutable before-port baseline.

## Constraints and design choice

Source remains in the user's re-tsl9 project after guarded delivery. Work on a staged copy, preserving previous sealed rounds. The pure callback module is a necessary reusable target component, not a chosen hybrid image or completed device runtime. Hybrid-versus-full Runtime and board identity remain unanswered. No network, original BIN execution/emulation, hardware, flashing or dependency installation.

## Review focus

- Fullword raw0x100 differs from zero, despite byte-truncated countdown; wrapping multiply1000 and B57E unsigned guards.
- Captured selector survives nested A128 calls; live config is read again after ROM/provider mutation.
- Config consumed-bit masks and ROM56 low-bit knowledge; failure prefixes retain earlier writes.
- 8214(2) runs before raw0 is tested; unused branches must not read unknown data.
- Callback registration, timer delivery and source presence are different from physical timing/actuation.

## Tasks

- [x] Create public-entry behavior tests against R23; observe compiled behavioral RED.
- [x] Implement freestanding A128/A212 and transparent 81DE/B574/CEBA/10692/9E8E plus narrowly needed wrapper dependencies, preserving every instruction's order.
- [x] Adapt existing general_helpers and host bridge, preserving explicit provider HALT/TRANSFER.
- [x] Run C/C++ tests, affected regression suites and original entry smoke checks; obtain independent source review.
- [x] Compile the same C source to RV32 C/C++ objects; inspect ELF, sections, symbols and relocations. Do not emit a dummy BIN or claim target startup/OTA.
- [ ] Update coverage, receipts and exact manifest; publish verified files/backups to re-tsl9 and re-run destination tests.

## Remaining full-objective work

A native linked image still requires exact board/MCU/ROM, startup/linker/IRQ/BLE/Flash/CAN runtime and image acceptance/recovery proof. This round does not mark the persistent native-BIN goal complete.

## Delivery snapshot

All source/review/compiler gates and actual project-root host/native builds have passed. This file is frozen before copying the analysis package; the final checkbox's authoritative outcome is the sibling analysis/round24-delivery.json receipt. No full native-BIN completion is claimed.
