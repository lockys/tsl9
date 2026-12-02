# Dispatcher copy and schedule continuation

The 66 bytes at `0x1432E..0x14370` are compiled from C/C++ architectural instructions, with three direct calls and two indirect calls through resident slot `0x4004C`; after linking at the original address they match the existing image byte-for-byte. The fragment copies two 16-byte fields from the `s0` record into the table buffer, then calls `0x13138`, `0x9124` and `0x13DD4`. It depends on the original dispatcher frame, table pointer and unconfirmed resident/scheduler contracts and cannot be invoked independently or treated as functionally complete.

An isolated 201-file build reproduces both 76,800-byte candidates and passes the failure control. Of the 3,128-byte carrier, 664 bytes are compiled from source and 2,464 remain opaque original bytes; installed ROM, RAM, complete behavior and flashing compatibility are unverified.
