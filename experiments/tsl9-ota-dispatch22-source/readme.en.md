# Two more field stores

The 50 bytes at `0x146E8..0x1471A` are compiled from C/C++ architectural instructions, with two direct calls; after linking at the original address they match the existing image byte-for-byte. The fragment shifts and masks more bits into `sp+68` and `sp+72`, then calls `0xD4E0` and `0x1008A`. It depends on the original dispatcher frame and unconfirmed stack/state contracts and cannot be invoked independently or treated as functionally complete.

An isolated 217-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,602 bytes are compiled from source and 1,526 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
