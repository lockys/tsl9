# Dispatcher table-bit checks

The 50 bytes at `0x142FC..0x1432E` are compiled from C/C++ architectural instructions, with two direct calls and two compressed branch relocations; after linking at the original address they match the existing image byte-for-byte. The fragment uses the table pointer at GP+84 to XOR-check two fields of the `s0` record and, when those bits are set, calls `0x9B02` / `0xFA3C`. It depends on the original dispatcher frame and unconfirmed table/function contracts and cannot be invoked independently or treated as functionally complete.

An isolated 200-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 598 bytes are compiled from source and 2,530 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
