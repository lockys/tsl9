# Commands 185/186 dispatch

The 52 bytes at `0x14446..0x1447A` are compiled from C/C++ architectural instructions, with two direct calls and six branch relocations; after linking at the original address they match the existing image byte-for-byte. Command 185 forwards to a far handler; 186 requires `s2==1` and `s0[0]==2`, then calls `0x1264E`/`0x136D0` and returns to the epilogue. It depends on the original dispatcher frame and unconfirmed message contracts and cannot be invoked independently or treated as functionally complete.

An isolated 205-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 930 bytes are compiled from source and 2,198 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
