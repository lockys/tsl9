# OTA dispatcher continuation [0x14a1e, 0x14a24)

The existing static instruction record `analysis/v4160-gatt-ingress-2026-10-21/native/src/gatt_ingress_native.c` records an incoming branch at 0x142e4 and two instructions here: `c.li s3, 0` followed by `jal zero, 0x142ee`. This clears s3 and transfers control back into the dispatcher; it is not an independently callable function. The following instruction begins at 0x14a24. The meaning of s3 and runtime behavior remain unproved.

The candidate builder compiles `src/native/receive/ota_dispatch_14a1e.inc` in C and C++, verifies the section, symbol and relocation, links at 0x14a1e, and compares all six bytes against the opaque original carrier before substitution. The conditional full-payload link itself still uses the carrier.

With Android NDK 27.1 LLVM, `scripts/verify-full-source-isolation.py` passed in an external source-only tree (248 copied inputs), including C and C++ builds, a synthetic conditional-link failure control, and a mutation of `c.li s3, 0` to `c.li s3, 1` rejected before candidate output. Both 76,800-byte candidates have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. The mutation control is exercised during the first (C) build; both unmodified modes are checked.

The isolated inputs still contain opaque original bytes, and strict linking leaves the resident ROM entry undefined. These static byte comparisons do not establish ROM/ABI compatibility, runtime behavior, boot or OTA operation, flashability, or hardware safety; no hardware validation was performed. REA tools were unavailable; these observations derive from the existing static record and local toolchain, not REA evidence.
