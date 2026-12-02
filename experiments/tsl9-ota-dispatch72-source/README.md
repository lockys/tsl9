# OTA dispatcher continuation [0x14be4, 0x14bf6)

The existing static instruction record in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` and digest-checked payload support this in-frame continuation. It sets `a4 = gp + 104`, loads `a5` from address `0x4004c` and `a0` from `[a4]`, sets `a2 = 256`, then calls through `a5`. The preceding nonzero branch supplies `a1 = s0 + 2`. The function pointer's identity, `gp` provenance and semantic purpose are not established. This is not a callable standalone function. The next instruction is at `0x14bf6`. The record and payload are not independent evidence.

`verify.py --tool-dir <LLVM-bin>` checks original-address C/C++ bytes and an immediate mutation. The candidate builder and conditional diagnostic independently compile, compare and substitute these 18 bytes. Full-source isolation checks rejection of the mutation and a synthetic conditional-link failure. With Android NDK 27.1 LLVM these checks passed; both isolated 76,800-byte candidates have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`.

No REA Evidence or runtime execution was obtained. The candidate still contains opaque original bytes; ROM/ABI, RAM ownership, persistence and hardware safety remain unresolved. Do not flash on this basis.
