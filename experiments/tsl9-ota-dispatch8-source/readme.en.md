# Command 169 compare and later ordinals

The 70 bytes at `0x143A4..0x143EA` are compiled from C/C++ architectural instructions, with seven branch relocations; after linking at the original address they match the existing image byte-for-byte. The fragment compares a table byte at GP+84 with the `s0` record, branching to `0x14A96` on a match or to `0x1411A` with command 169 otherwise, then filters 187/176/175. It depends on the original dispatcher frame and unconfirmed table/command contracts and cannot be invoked independently or treated as functionally complete.

An isolated 203-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 786 bytes are compiled from source and 2,342 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
