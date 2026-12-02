# v4.1.60 wrapper at 0x12aa0 (offline projection)

The original 30 bytes at `0x12aa0..0x12abd` are decoded by
`test_projection.py` after checking the complete BIN SHA-256
`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
The existing reconstruction is in `src/native/receive/callback_flow.c`;
`projection.c` is a separate host-executable behavioral projection, not a
replacement for that source or a firmware ABI.

The wrapper saves the incoming argument and return address, calls `0x1070a`,
then reloads the argument and saved return address. It restores the stack and
tail-jumps to `0x129c4` if the reloaded argument is zero, otherwise to
`0x16dac`. A callee that changes the saved argument or return address changes
the corresponding observed output; calling the values unconditionally
"original" would incorrectly rule that out.

The test compares a finite original-instruction interpreter to C11 and C++17
host builds, including injected callee mutations, address wrap, and mutations of
three C projections. Each of the 30 instruction bytes is also checked against
a pinned identity; this is an identity check, not proof of opcode semantics.
Both models assume the call returns with `sp` unchanged and all word accesses
succeed in ordinary little-endian synthetic memory. Some synthetic stack
addresses are misaligned; those cases do not establish hardware behavior. The
model stops *before* the tail target and does not model arbitrary callee register
side effects, interrupts, faults, MMIO, reachability, or device execution.

Run from the repository root:

```
python experiments/v4160-call-wrapper-12aa0/test_projection.py
python -O experiments/v4160-call-wrapper-12aa0/test_projection.py
```

The test reuses the local MSVC and original-BIN paths in
`experiments/v4160-dispatch-classify-148b4/test_iteration.py`. It prints the
local Visual Studio environment's `vswhere.exe` warning on this machine even
when compilation succeeds.
