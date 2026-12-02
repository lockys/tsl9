# Dispatcher continuation [0x14bb8, 0x14bc0)

The existing static instruction/relocation record at `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` shows a call to 0x17b92, `li a2, 0`, and a jump to 0x14c42. This is a continuation in the existing dispatcher frame, not an independently callable function. The call's semantics and runtime behavior are unknown. The next unported address is 0x14bc0.

`src/native/receive/ota_dispatch_14bb8.inc` is compiled as C and C++, checked for section, symbol and two relocations, and linked without relaxation at its original address. Both the candidate builder and conditional payload diagnostic compare the eight linked bytes with the corresponding carrier before substitution. The carrier and existing instruction record are not independent evidence.

The 264-file source-only isolation test passed with Android NDK 27.1 LLVM. Both 76,800-byte candidate outputs have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. The synthetic conditional-link failure and `li a2, 0` to `li a2, 1` mutation were rejected before output; the mutation is rejected in the diagnostic's first C pass, not independently tested in C++. The isolated tree still contains opaque original bytes.

Strict linking still lacks the resident ROM entry. ROM/ABI, RAM ownership, boot, OTA persistence and flash safety remain unproved. No hardware or target execution was performed; do not flash the candidates. REA tools were unavailable; observations use the existing static record and local LLVM, not REA Evidence.
