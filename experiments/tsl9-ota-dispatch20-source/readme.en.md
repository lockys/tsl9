# Compare then mask-store

The 50 bytes at `0x1467A..0x146AC` are compiled from C/C++ architectural instructions, with one direct call and one branch relocation; after linking at the original address they match the existing image byte-for-byte. When `sp+38==8` it packs a 10-bit value, merges it with the high bits at `sp+68`, stores the result, and calls `0xD4EA`. It depends on the original dispatcher frame and unconfirmed stack/state contracts and cannot be invoked independently or treated as functionally complete.

An isolated 215-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,492 bytes are compiled from source and 1,636 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
