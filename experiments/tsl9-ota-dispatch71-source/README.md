# OTA dispatcher continuation [0x14bda, 0x14be4)

The local static instruction record in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` and the digest-checked payload support this in-frame continuation: load the byte at `s0+1` into `a5`, set `a1` to `s0+2`, and branch to `0x14c10` if the byte is zero. This is not a callable function; register provenance and the meaning of the branch remain unknown. The next instruction is at `0x14be4`. The static record and payload are not independent evidence.

`verify.py --tool-dir <LLVM-bin>` checks C and C++ original-address bytes and an immediate mutation. The candidate builder and conditional diagnostic check and replace the same ten bytes; full-source isolation checks rejection of the mutation and a synthetic conditional-link failure. With Android NDK 27.1 LLVM all checks passed; both isolated 76,800-byte candidates have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`.

No REA Evidence or runtime execution was obtained. The candidate still contains opaque original bytes; ROM/ABI, RAM ownership, persistence and hardware safety remain unresolved. Do not flash on this basis.
