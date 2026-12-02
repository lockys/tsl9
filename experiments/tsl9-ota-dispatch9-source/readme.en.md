# Command 175 compare and join

The 92 bytes at `0x143EA..0x14446` are compiled from C/C++ architectural instructions, with five direct calls and four branch relocations; after linking at the original address they match the existing image byte-for-byte. The fragment requires `s2==2`, packs two bytes from `s0` into a 16-bit value, calls `0x90B0`/`0x9334`, and on a match notifies `0x9EF0` and may clear table bit 3 then call `0x13138`/`0x820C`, finally forwarding command 175 to `0x1411A`. It depends on the original dispatcher frame and unconfirmed table/queue contracts and cannot be invoked independently or treated as functionally complete.

An isolated 204-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 878 bytes are compiled from source and 2,250 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
