# Outer optional path: static cross-check

Image SHA-256: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; file offset zero maps to guest `0x8000`. Independent static disassembly using indexed radare2 `rasm2` 6.2.4 on the pinned bytes yields:

```text
c832  5000      addi a2, sp, 4
c834  a145      li a1, 8
c836  0545      li a0, 1
c838  efb01fa7  jal ra, 0x82a8
c83c  83476100  lbu a5, 6(sp)
c840  89cb      beqz a5, 0xc852
c842  33358000  snez a0, s0
c846  0505      addi a0, a0, 1
c848  ef30002b  jal ra, 0xfaf8
c84c  4800      addi a0, sp, 4
c84e  ef30e022  jal ra, 0xfa7c
c852  8947      li a5, 2
```

The preceding `0xc82a` skips this block when the tested configuration bit is zero, and `0xc830` skips it when the `0x8202` result is nonzero. On fallthrough, `0x82a8` is called with `(1, 8, sp+4)`; a nonzero byte loaded from `sp+6` selects calls to `0xfaf8` with `s0 != 0 ? 2 : 1` and then `0xfa7c` with `sp+4`. This agrees with the ordering in the existing synthetic `experiments/v4160-c7e8-portable-next/provider.c` model.

This is static decoding, not independent instruction execution. In particular, the load does not itself prove how the unknown provider populates the byte; actual provider behavior, register preservation, runtime reachability, device state, and complete firmware equivalence remain unverified. The portable expiry candidate in this directory previously assumed a nonzero `0x8202` return and does not by itself execute this outer block.
