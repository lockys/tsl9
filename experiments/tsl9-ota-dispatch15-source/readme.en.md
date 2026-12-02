# Jump-table case 2 gate and copy

The 36 bytes at `0x14552..0x14576` are compiled from C/C++ architectural instructions, with one direct call and one branch relocation; after linking at the original address they match the existing image byte-for-byte. A nonzero flag returns to the epilogue; otherwise 29 bytes are copied through resident slot `0x40048` onto the stack and `0x82A8` is called. It depends on the original dispatcher frame and unconfirmed RAM/copy contracts and cannot be invoked independently or treated as functionally complete.

An isolated 210-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,182 bytes are compiled from source and 1,946 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
