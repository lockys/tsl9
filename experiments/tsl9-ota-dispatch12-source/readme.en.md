# Commands 208/240 dispatch

The 54 bytes at `0x144C2..0x144F8` are compiled from C/C++ architectural instructions, with two direct calls and five branch relocations; after linking at the original address they match the existing image byte-for-byte. Command 208 forwards to a jump table; 240 requires a length greater than 13, checks via `0x92F2`, then calls `0x126A0` and returns to the epilogue. It depends on the original dispatcher frame and unconfirmed message contracts and cannot be invoked independently or treated as functionally complete.

An isolated 207-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,056 bytes are compiled from source and 2,072 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
