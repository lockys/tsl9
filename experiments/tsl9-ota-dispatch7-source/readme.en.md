# Dispatcher gate and ordinal filter

The 52 bytes at `0x14370..0x143A4` are compiled from C/C++ architectural instructions, with one direct call and seven branch relocations; after linking at the original address they match the existing image byte-for-byte. The fragment first tests bit 3 of a table byte and, when set, calls `0xE20C` then returns to the epilogue; otherwise it filters command values 166/167/169, and the 169 path also compares length 25 against `s2`. It depends on the original dispatcher frame and unconfirmed table/command contracts and cannot be invoked independently or treated as functionally complete.

An isolated 202-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 716 bytes are compiled from source and 2,412 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
