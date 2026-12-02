# OTA dispatcher continuations [0x14c78, 0x14c8a)

Static reconstruction from the instruction and relocation record in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c`. At 0x14c78, call 0x12f7a and jump to 0x14bfa. The separate entry at 0x14c7e sets `a1=2`, copies `s1` to `a0`, calls 0x13e0e, and jumps to 0x141bc. These are dispatcher-frame continuations, not independently callable functions; the interval ends at the end of the existing code carrier. Callee semantics and runtime behavior are not established.

With Android NDK 27.1 LLVM, `python experiments/tsl9-ota-dispatch78-source/verify.py --tool-dir <LLVM-bin>` reports identical original-address bytes and different mutated bytes for both C and C++. `scripts/verify-full-source-isolation.py --tool-dir <LLVM-bin> --out <new-external-directory>` passed with 273 copied inputs. Both outputs are 76,800 bytes, SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`; synthetic conditional failure and fragment mutation were rejected before producing candidates.

The reference is an opaque source carrier, not an independent runtime observation. Other opaque spans remain; strict linking still leaves the resident ROM symbol unresolved. No hardware or flash validation, global index bounds, RAM ownership, or installed-ROM compatibility is proved. Do not flash these diagnostic outputs.
