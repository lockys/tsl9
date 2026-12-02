# Two more mask-stores

The 60 bytes at `0x146AC..0x146E8` are compiled from C/C++ architectural instructions, with two direct calls; after linking at the original address they match the existing image byte-for-byte. The fragment shifts and masks values into `sp+68` and `sp+72`, then calls `0xD472` and `0xD322`. It depends on the original dispatcher frame and unconfirmed stack/state contracts and cannot be invoked independently or treated as functionally complete.

An isolated 216-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,552 bytes are compiled from source and 1,576 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
