# v4.1.60 callback flow at 0x1070a (offline projection)

This is a host-side event projection of original BIN instructions
`0x1070a..0x1074b`, not firmware ABI or a replacement for the existing
architecture-specific reconstruction in `src/native/receive/callback_flow.c`.
The pinned BIN SHA-256 is
`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.

The decoded sequence saves `ra`, calls `0x10032` with incoming argument state,
then calls `0x1061c` with `a0=0`. It next reads an indirect target from
`[0x40048]`, invokes `target & ~1` with `(a0,a1,a2)=(0x2000bfb8,0,12)`,
calls `0x9af0`, calls `0x90b0` with `a0=0x9b36`, restores `ra` and `sp`, and
tail-jumps to `0x90b0` with `a0=0x107c0`. The indirect target is read after
the first two calls, so their injected memory changes affect it. It is not
valid to claim these calls successfully register anything merely from the
addresses passed to them.

`test_projection.py` compares a finite instruction interpreter with compiled
C11/C++17 models, including synthetic callback register/memory effects, an
odd indirect target, and a stack slot aliased with `[0x40048]`. The test checks
five deliberately broken C variants and checks each instruction byte against
its pinned identity; byte pinning is not an independent semantics proof.
Callbacks assume normal return and unchanged `sp`; other registers, provider
bodies, MMIO, faults, interrupts, reachability, the final tail target and real
hardware are outside scope. Misaligned synthetic stack examples do not imply
such accesses succeed on the device.

```
python experiments/v4160-call-wrapper-1070a/test_projection.py
python -O experiments/v4160-call-wrapper-1070a/test_projection.py
```

The test reuses the prior wrapper's helpers and its local compiler/BIN paths.
The local MSVC environment may print a missing `vswhere.exe` warning even when
compilation succeeds.
