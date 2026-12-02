# Jump-table cases and gated copy

The 54 bytes at `0x1473E..0x14774` are compiled from C/C++ architectural instructions, with three direct calls and two branch relocations; after linking at the original address they match the existing image byte-for-byte. Two cases call `0x13BA6` then return to the epilogue; another copies 8 bytes through `0x40048` when a flag is zero, then calls `0x82A8`. It depends on the original dispatcher frame and unconfirmed table/copy contracts and cannot be invoked independently or treated as functionally complete.

An isolated 219-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,692 bytes are compiled from source and 1,436 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
