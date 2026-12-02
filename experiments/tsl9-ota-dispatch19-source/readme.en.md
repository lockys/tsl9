# Two more packed halfwords

The 68 bytes at `0x14636..0x1467A` are compiled from C/C++ architectural instructions, with two direct calls; after linking at the original address they match the existing image byte-for-byte. The fragment packs two more stack halfword groups and calls `0x82A8` with `a1=7` then `a1=3`. It depends on the original dispatcher frame and unconfirmed stack/feature contracts and cannot be invoked independently or treated as functionally complete.

An isolated 214-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,442 bytes are compiled from source and 1,686 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
