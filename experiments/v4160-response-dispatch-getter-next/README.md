# Offline response → entry → getter → next branch

`model.compose(image, registers, memory, provider, entry, getter, next_branch=None)` composes the existing pinned response/entry model with caller-supplied C-compatible functions. Tests compile the existing `entry.c`, `getter_81aa.c`, and `next_12a14.c` with MSVC C11 and C++17 in separate temporary directories. The response model pins the complete original image to SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; the API does **not** authenticate the supplied functions or guarantee their source or compilation provenance.

The accepted response passes its live registers, including provider-modified `sp`, `s0`, and `gp`, into entry and getter. `gp` must exist at the getter boundary. The entry sets `ra=0x12a14`; the getter reads one byte at `(gp+167) mod 2^32` and returns to `ra & ~1`. Optionally the next branch executes from `0x12a14` until `0x821e` or `0x12a5e`; it is not a return from the whole dispatcher. Its conditional halfword read is little-endian with per-byte address wrapping. All reads must be mapped; stores create bytes. Missing callback reads are recorded and raised after the C function returns because exceptions cannot cross a ctypes callback. The getter and next callbacks also record the first ordinary Python exception, return zero to C, and raise it after C returns; an exception takes precedence over missing reads. The inherited entry store callback similarly records ordinary Python exceptions and re-raises them after entry returns; it does not roll back partial writes. No result is returned on a reported read failure; provider side effects outside the map cannot be rolled back.

The response, entry, getter and next output refer to the same returned memory map. `entry.pre_entry_memory` is a separate pre-entry snapshot. Entry's existing events remain unchanged; getter and next contain cumulative ordered entry stores and subsequent reads. Response's own write ledger remains response-only, so its writes precede the entry events. The caller's input memory is copied by the response model. Rejection skips entry and later functions.

The test suite separately connects the `0x12a5e` exit to compiled `restore_12a5e_next.c`, checking read order, restored registers and return PC on ordinary and wrapping synthetic stacks. A compiled negative control reads the saved return address twice instead of restoring `s0`, and is detected by those cases. This continuation is a test, not part of the `compose` API; its callback records absent bytes and the test rejects them after C returns, although the tested saved words are fully mapped. It does not model any intervening writes.

These are bounded synthetic models, not continuous CPU execution, device evidence, fault/MMIO simulation, or a guarantee of provider ABI behavior. The synchronous callbacks assume C functions return normally and do not mutate state through callbacks; code remains fixed even if synthetic data addresses alias image addresses. No device is used.

Run from the repository root:

```
python experiments/v4160-response-dispatch-getter-next/test_composition.py
python -O experiments/v4160-response-dispatch-getter-next/test_composition.py
```
