# OTA dispatcher continuation [0x14c28, 0x14c32)

The local V4.1.60 static instruction record in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` records `a1=0`, `a0=s1`, a call to `0x13f7e`, then a jump to `0x14bfa`. This is an in-frame fragment, not an independently callable function. The callee's semantics and runtime state are not established. The record and digest-checked carrier are not independent evidence. The next instruction is at `0x14c32`.

With Android NDK 27.1 LLVM, `verify.py --tool-dir <LLVM-bin>` linked C and C++ at the original address: all 10 bytes matched the carrier, while changing zero to one produced different bytes in both modes. `scripts/verify-full-source-isolation.py` passed with 270 copied files, both language modes, conditional-link verification, and rejection of synthetic conditional-link failure and fragment mutation before candidate production. The builder and conditional diagnostic validate the fragment before replacing carrier bytes.

The source-only tree still contains opaque original bytes. No REA evidence, target execution, ROM/ABI validation, hardware validation, or flash safety is claimed. Do not flash on this basis.
