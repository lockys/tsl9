# Commands 193/192 dispatch

The 72 bytes at `0x1447A..0x144C2` are compiled from C/C++ architectural instructions, with four direct calls and eight branch relocations; after linking at the original address they match the existing image byte-for-byte. Command 193 forwards to a far handler; values above 193 fall through to the later 208/240 path; 192 branches on `s2` and `s0[0]`, and the value-2 path calls `0x13BA6` then `0x12AA0` three times before returning to the epilogue. It depends on the original dispatcher frame and unconfirmed callback contracts and cannot be invoked independently or treated as functionally complete.

An isolated 206-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 1,002 bytes are compiled from source and 2,126 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
