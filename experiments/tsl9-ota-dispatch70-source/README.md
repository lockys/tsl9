# OTA dispatcher continuation [0x14bc0, 0x14bda)

The existing static record `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` records a call to 0x17b92, a zero-result branch to 0x14c32, a comparison of s2 with 0x102 leading to 0x14098 on inequality, and a byte comparison at s0+0x101 with 0x5a leading to 0x14c28 on inequality. The source is an in-frame continuation, not a callable function. Meaning of the call, register provenance and runtime effects remain unknown. The next instruction is at 0x14bda.

`verify.py --tool-dir <LLVM-bin>` compiles and links the fragment in C and C++ at 0x14bc0 without relaxation, comparing all 26 bytes against the digest-checked opaque payload. Changing 0x5a to 0x5b must differ in both modes. Verified with Android NDK 27.1 LLVM. This is a byte comparison, not a builder rejection test; the payload and static record are not independent evidence.

The candidate builder and conditional payload diagnostic compile and validate this 26-byte interval in C and C++ before replacing the corresponding carrier bytes. Full-source isolation copied 265 files and built both candidates with Android NDK 27.1 LLVM; both outputs were 76,800 bytes with SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. The isolated test also verified rejection of a synthetic conditional-link failure and a 0x5a-to-0x5b fragment mutation before producing candidates. The standalone byte comparison passed in both modes, including its mutation controls.

No firmware was executed. Existing opaque bytes, unresolved ROM/ABI and RAM ownership, OTA persistence, and hardware/flash safety remain limitations. No REA Evidence is available; this uses the local static record and LLVM only. Do not flash on this basis.
