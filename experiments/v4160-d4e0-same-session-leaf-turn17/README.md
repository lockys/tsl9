# Disabled

This is a copy of the turn14 probe, explicitly disabled for both CLI and `run()` callers. The requested same-session leaf compilation, independent snapshot and pins, complete relocation checks, and mutation tests are **not implemented**. No success claim is made.

The revised policy permits only the byte-exact pinned turn9 `leaf.c` and its `<stdint.h>`, using a pinned session-temporary header snapshot and actual compile `-H` and depfile checks for exactly the source and header. This policy is **not yet implemented**; the earlier literal no-includes restriction is no longer the requested policy. The CLI exits 1 with `passed` and `leaf_object_checks_passed` both false. No linking or target execution is performed.
