# 0x14098 conditional epilogue candidate

Static evidence only: actual `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (base 0x8000, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`) and actual `src/native/receive/ota_epilogue_14098.inc` (SHA-256 `040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f`). Their correspondence is a static observation, not a source build or equivalence proof. The pinned actual source spells the loads, stack adjustment and return, but does not establish runtime reachability.

At 0x14738 `ef 40 ef b1` is JAL ra,0x8a56, link 0x1473c. **If** that call returns to 0x1473c, `b1 ba` is C.J to 0x14098. Neither return nor reachability is established. The call may alter caller-saved registers and memory; inputs below are arbitrary post-call values, not inferred from before the call. SP preservation and the frame's continued validity are assumptions, not findings.

At 0x14098, bytes `fa 50 6a 54 da 54 4a 59 ba 59 29 61 82 80` encode:

| PC | Static instruction |
|---|---|
| 0x14098 | c.lwsp ra,188(sp) |
| 0x1409a | c.lwsp s0,184(sp) |
| 0x1409c | c.lwsp s1,180(sp) |
| 0x1409e | c.lwsp s2,176(sp) |
| 0x140a0 | c.lwsp s3,172(sp) |
| 0x140a2 | c.addi16sp sp,192 |
| 0x140a4 | c.jr ra (ret), first transfer |

`candidate.c` models only [0x14098,0x140a4): five little-endian 32-bit frame loads and SP + 192 modulo 2^32. It returns every modified RV32 register: ra/x1, s0/x8, s1/x9, s2/x18, s3/x19, sp/x2. No memory is modified; all other registers are unchanged. It does not execute or model the transfer itself: conditionally its architectural target is restored ra with bit 0 cleared, subject to target instruction-address alignment and exceptions. No callee behavior, previous computation, eventual return destination, traps, or hardware behavior is claimed.

C contract: CHAR_BIT=8 and uint32_t/uintmax_t exist. `frame` points to at least 192 readable contiguous unsigned-char bytes in ordinary non-volatile memory; no concurrent, signal, MMIO, alias-dependent, or intermediate observation; loads may be decomposed into bytes without observable difference. The result object returned by value is separate from the frame. The supplied RV32 `sp` is a numeric target address, not a host pointer; frame offsets correspond to that target SP. For the comparison, target addresses sp+172 through sp+191 must be valid aligned loads with no address wrap or exception, and frame bytes reflect the target's little-endian memory at entry. The target's new SP is modulo 2^32. C byte reads need not reproduce target load atomicity or ordering. These conditions are not proven. Unsigned shifts use uintmax_t and truncate explicitly; no host endianness is assumed.

`check.py` pins and reads all three full files before and after, including failure paths; reads are not atomic and cannot detect mutate-and-restore. It independently decodes selected instruction fields, checks explicit source and C structure and semantics, and rejects all one-bit mutations in the actual incoming and epilogue windows through tests. Source/C mutation tests are in-memory only. Hash pins do not prove external provenance. CLI always returns JSON `passed: false` and exit 1, including unknown arguments; `bounded_passed` denotes only these narrow static checks.

Run with indexed `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`, using `-B -m unittest discover -s experiments/v4160-opaque-14098-candidate-turn49 -v`, then repeat with `-B -O`. No compiler, C execution, ISA execution/simulation, or hardware is used.
