# 208-path tail and filter call

The 36 bytes at `0x1471A..0x1473E` are compiled from C/C++ architectural instructions, with one direct call and one compressed jump; after linking at the original address they match the existing image byte-for-byte. After finishing the `sp+72` store, the fragment calls `0x8A56` with command 208 and returns to the epilogue. It depends on the original dispatcher frame and unconfirmed filter contracts and cannot be invoked independently or treated as functionally complete.

An isolated 218-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,638 bytes are compiled from source and 1,490 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
