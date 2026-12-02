# OTA dispatcher 0x14122 fragment

`src/native/receive/ota_dispatch_14122.inc` reconstructs `[0x14122,0x1417a)` (88 bytes) as architectural instructions. It uses the existing dispatcher frame and registers; it is not independently callable. The compare loop, branches to 0x14098 and 0x1411a, and calls to 0x13e0e and 0x13dd4 retain their original coordinates. The call addresses in the fragment link are numeric witnesses, not proof of provider behavior.

`source-ota-epilogue.py` checks the section, symbol and exact relocation list, links without relaxation at 0x14122, and the candidate builder and conditional diagnostic compare the result with the carrier before selection. The source-only isolation inventory includes the fragment.

Verified with the existing Android NDK 27.1.12297006 LLVM tool configuration: `python scripts/verify-full-source-isolation.py --tool-dir <NDK-LLVM-bin> --out <new-directory-outside-repo>`. C and C++ passed original-address comparisons and isolated candidate construction; both 76800-byte outputs have SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`. Conditional failure, prior fragment mutation and this fragment's immediate mutation were rejected before output production. `experiments/tsl9-ota-dispatch-inventory/verify.py` and `experiments/tsl9-ota-dispatch-boundary/verify.py` passed.

The dispatcher still includes 42 carrier bytes `[0x141ac,0x141d6)` and the unrelated four-byte opaque data payload remains. This is static byte/link evidence, not runtime or hardware validation; strict linking still leaves the resident ROM unresolved and the output is not proven flashable.
