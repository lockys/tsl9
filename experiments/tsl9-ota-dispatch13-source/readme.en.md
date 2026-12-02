# Command 176 and 208 jump table

The 54 bytes at `0x144F8..0x1452E` are compiled from C/C++ architectural instructions, with two direct calls and three branch relocations; after linking at the original address they match the existing image byte-for-byte. Command 176 calls `0x13BA6`/`0x13C4E` then returns to the epilogue when `s0[0]==1`, otherwise it forwards; 208 indexes a five-way jump table from `s0[0]`. It depends on the original dispatcher frame and unconfirmed table/state contracts and cannot be invoked independently or treated as functionally complete.

An isolated 208-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,110 bytes are compiled from source and 2,018 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
