# Stack halfword packing

The 42 bytes at `0x14576..0x145A0` are compiled from C/C++ architectural instructions, with one direct call; after linking at the original address they match the existing image byte-for-byte. The fragment packs stack bytes into two halfwords, then calls `0x82A8` with `a0=1` and `a1=11`. It depends on the original dispatcher frame and unconfirmed stack/feature contracts and cannot be invoked independently or treated as functionally complete.

An isolated 211-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,224 bytes are compiled from source and 1,904 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
