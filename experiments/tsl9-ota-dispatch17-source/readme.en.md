# Stack word packing

The 70 bytes at `0x145A0..0x145E6` are compiled from C/C++ architectural instructions, with one direct call; after linking at the original address they match the existing image byte-for-byte. The fragment packs stack bytes into two words, then calls `0x82A8` with `a0=1` and `a1=5`. It depends on the original dispatcher frame and unconfirmed stack/feature contracts and cannot be invoked independently or treated as functionally complete.

An isolated 212-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,294 bytes are compiled from source and 1,834 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
