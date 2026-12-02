# Dispatcher continuation [0x14b9c, 0x14bb8)

Static instruction and relocation observations from `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c`: the incoming byte in `a5` is compared with 2 and 3. Value 2 branches to 0x14c50; values other than 3 branch to 0x14098. Value 3 calls 0x17b92, loads byte `[s0+1]`, branches to 0x14c78 if zero, otherwise calls 0x13084 and jumps to 0x14bfa. This is a continuation using the dispatcher's existing frame, not an independently callable function. Call semantics and runtime behavior are not established.

`src/native/receive/ota_dispatch_14b9c.inc` is compiled for C and C++, checked for section, symbol and six relocations, linked without relaxation at 0x14b9c and compared against the 28-byte carrier before substitution. Both candidate builder and conditional full-payload link use the compiled fragment. The carrier and instruction record are not independent provenance.

The 263-file source-only isolation test passed with Android NDK 27.1 LLVM. C and C++ outputs are each 76,800 bytes, SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. A synthetic conditional-link failure and a `li a4, 2` to `li a4, 1` mutation were rejected before output; mutation rejection occurs in the conditional link's first C pass, not an independent C++ negative test. The isolated tree still contains opaque original bytes.

Strict linking still lacks the resident ROM entry; ROM/ABI, RAM ownership, boot, OTA persistence and flash safety remain unproved. No hardware or target execution was performed. Do not flash these candidates. REA tools were unavailable; this uses the existing static record and local LLVM, not REA Evidence.
