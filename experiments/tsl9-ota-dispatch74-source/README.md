# OTA dispatcher continuation [0x14c10, 0x14c28)

The local V4.1.60 static instruction record (`experiments/tsl9-v4160-startup/src/gatt_ingress_native.c`) and digest-checked carrier support this in-frame sequence: read a word at `gp+100` into `a0`, read an indirect call target from `0x4004c`, set `a2=256`, call that target with other incoming registers unchanged, call `0x12f48`, and jump to `0x14bfa`. This is not independently callable. The indirect target's identity, call semantics, frame and runtime behavior are not established. The record and carrier are not independent evidence. The next instruction is at `0x14c28`.

`verify.py --tool-dir <LLVM-bin>` linked C and C++ at the original address: all 24 bytes matched the carrier, and changing 256 to 255 produced different bytes in both modes. With Android NDK 27.1 LLVM, the source-only isolation build passed in both modes; its synthetic conditional-link failure and fragment mutation were rejected before candidate production. The candidate builder and conditional diagnostic validate this fragment before replacing carrier bytes.

The remaining payload still includes opaque original bytes. No REA evidence, runtime execution, ROM/ABI validation, hardware validation, or flash safety is claimed. Do not flash on this basis.
