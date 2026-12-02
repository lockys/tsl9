# Three halfwords then rejoin filter

The 58 bytes at `0x14774..0x147AE` are compiled from C/C++ architectural instructions, with one compressed jump; after linking at the original address they match the existing image byte-for-byte. The fragment packs three stack halfwords, sets command 210 and `a3=8`, then jumps back to the existing `0x8A56` call. It depends on the original dispatcher frame and unconfirmed filter contracts and cannot be invoked independently or treated as functionally complete.

An isolated 220-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,750 bytes are compiled from source and 1,378 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
