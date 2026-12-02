# Command 208 jump-table cases 0-2

The 36 bytes at `0x1452E..0x14552` are compiled from C/C++ architectural instructions, with four direct calls and two compressed jumps; after linking at the original address they match the existing image byte-for-byte. Cases 0 and 1 call `0x13BA6` and `0x12AD0` then return to the epilogue; case 2 calls `0x13BA6` first, with the rest still in the carrier. It depends on the original dispatcher frame and unconfirmed table contracts and cannot be invoked independently or treated as functionally complete.

An isolated 209-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,146 bytes are compiled from source and 1,982 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
