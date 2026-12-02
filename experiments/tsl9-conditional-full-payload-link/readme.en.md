# Conditional link with source-carried original sections

[繁體中文](README.md)

Run `python scripts/verify-conditional-full-payload-link.py --tool-dir <LLVM_BIN> --out <NEW_OUTPUT_DIR>`.
The test compiles the source-carried `0x14056..0x14C8A` code bytes and `0x1A69C..0x1A6A0` data into real sections, and links them with three conditional data aliases and the TX RAM model. Strict linking leaves `tsl9_boot_resident_40000`; providing its numeric address only as a diagnostic witness produces a complete 76,800-byte image in each language matching the existing candidate SHA-256.

This proves the link and byte layout only under the stated conditions. The entry, command paths and dispatcher through 67 total 2,756 bytes independently compiled from source instructions and checked fragment by fragment against the carrier; the remaining 372 bytes use opaque carriers. The resulting bytes are reassembled into a `.byte` diagnostic object, not linked as native fragment objects, and are not independent provenance. Global index invariants for the aliases, RAM ownership and installed ROM/ABI remain unproved. The diagnostic ELF has no PT_LOAD, and the resulting BIN is not validated as safe to flash; no firmware or hardware is executed. Potential authentication material is not disclosed here.
