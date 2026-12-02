# OTA dispatcher 0x141ac fragment

`src/native/receive/ota_dispatch_141ac.inc` reconstructs `[0x141ac,0x141d6)` (42 bytes), including the cross-fragment entry at 0x141ae. It uses the existing dispatcher frame and registers and is not independently callable. The scheduler address 0x9124 supplied at link time is a numeric witness, not evidence of provider behavior.

The existing integration in `scripts/source-ota-epilogue.py` validates the object section, symbol and relocations and links without relaxation at the original address. The candidate builder and conditional diagnostic compare the compiled bytes against the carrier before selection; the source-only isolation inventory includes the fragment.

Verified using Android NDK 27.1.12297006 LLVM with `python scripts/verify-full-source-isolation.py --tool-dir <NDK-LLVM-bin> --out <new-directory-outside-repo>`. Both C and C++ original-address comparisons and isolated candidate builds passed. Both 76800-byte outputs have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. Immediate and jump mutations were rejected before candidate output; conditional-link failure and earlier fragment mutation controls also passed. `experiments/tsl9-ota-dispatch-inventory/verify.py` and `experiments/tsl9-ota-dispatch-boundary/verify.py` passed. The inventory reports zero opaque carrier bytes selected in the dispatcher range; the unrelated opaque data payload remains.

These are static byte/link checks, not runtime or hardware validation. Strict linking still leaves resident ROM unresolved and the output is not proven flashable. The earlier dispatch79 README describes the state before this integration.
