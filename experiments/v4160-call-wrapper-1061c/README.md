# v4.1.60 callback entry 0x1061c (offline projection)

This host-side projection covers the original 20 bytes `0x1061c..0x1062f`,
pinned to BIN SHA-256
`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
The existing architecture-specific reconstruction remains in
`src/native/receive/callback_flow.c`; this experiment is not firmware ABI or a
replacement for it.

The code writes zero to byte `0x2000bfb8`, puts `0x1061c` in `a0` and
tail-jumps to `0x90b0`. The model stops before the tail target and tracks only
`sp`, `ra`, `a0..a2` and the byte store; it does not model other registers,
faults, MMIO, interrupts, device execution or the real target's behavior.

The test composes this operation with the prior `0x1070a` instruction/C
projections. The tail target's behavior is explicitly injected, assumed to
return normally with unchanged `sp`, and all other calls are also synthetic. In
the constructed case where the `0x1070a` entry stack pointer is `0x2000bfbc`,
the byte write aliases its saved return word at `0x2000bfb8`: an initial
`ra=0x12345679` is subsequently reloaded as `0x12345600`. The final tail target
is not executed, so this does not establish a real return or reachable stack
placement. Another synthetic case uses an unaligned stack; it does not prove
that unaligned word accesses succeed on the hardware.

The tests compare finite instruction models to host C11/C++17, exercise three
broken inner C variants, and reject changes to each pinned instruction byte.
Byte-identity checks are not independent opcode-semantics validation.

```
python experiments/v4160-call-wrapper-1061c/test_projection.py
python -O experiments/v4160-call-wrapper-1061c/test_projection.py
```

The local compiler may warn that `vswhere.exe` is missing even when compilation
succeeds. The test reuses the previous wrapper's compiler/BIN helpers.
