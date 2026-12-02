# v4.1.60 counter composition: conditional abstract check

**Result:** for the explicitly assumed post-call synthetic state, the hand-derived bounded model selects a two-byte load at `0x1ab50`, outside the eight bytes `[0x1ab48,0x1ab50)`. This is **not** a demonstrated real execution, reachable state, or product bypass. The script is an abstraction, not an instruction emulator; it does not independently validate the modeled call's implementation or prove that this state can occur.

## Provenance and reproducibility

Source is the local `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at `0x8000`, length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The windows in `verify.py` were independently transcribed from radare2 6.2.4 RV32 disassembly of that image; the model was written for this experiment, not imported from turn72/73. Those prior experiments motivated the predicates. The entire image hash plus instruction windows are checked read-only. The digest pins identity, not external authenticity.

Run from this directory: `python -B verify.py`, `python -B -m unittest -v test_verify`, and repeat with `python -O -B` in place of `python -B`. No assert statements are used by the checker, so optimized mode retains validation.

## Instruction composition

Scope begins at `0xa0d4`, conditional on prior control flow reaching it; in particular `0xa0c8`, `0xa0cc`, `0xa0d0` require nonzero `a0`, `s0`, `s1` respectively. `0xa0d4..0xa0e0`: `lui a5,0x40; lw a5,76(a5); li a2,12; mv a1,s3; addi a0,sp,4; jalr a5`. Thus target is the word at `0x4004c`; the arguments do not establish what it writes. Assume it returns normally, preserving `sp` and `gp`, with the listed synthetic memory state **after** its effects. No claim is made that it writes a 12-byte buffer.

`0xa0e2` calls `0x81f8`, whose checked `auipc; lbu; ret` reads byte `0x2000beea` into `a0`; assume it equals 1. `0xa0e6` loads `gp+0xaa=1` into `a5`, and `0xa0ea` branches equal to `0xa1f6`, skipping `0xa0ee..0xa0fa` including the increment/mask/store of `gp+176`. At `0xa1f6`, unchanged nonzero `a5` branches to `0xa114`. If it is zero, the jump at `0xa1fa` goes to `0xa1e2`, which checks `gp+0xaf`; it is not an unconditional direct exit.

`0xa114..0xa120`: `lw a5,8(sp); lbu a4,10(sp); srli a5,8; andi a5,15; slli a5,8; or a5,a4`. Little-endian aligned stack word and bytes `sp+9=07`, `sp+10=a9` give `X=0x7a9`. `0xa122..0xa12e` subtract 1961, truncate to 16 bits by shift left/right 16, and `bltu 178,result,0xa1e8`; thus the valid interval is `0x7a9..0x85b`. `0xa132` calls `0x81ee`, checked leaf `auipc; lbu; ret` reading `0x2000bed5`; synthetic value 0 avoids the branches on 1 and 2 at `0xa13c` and `0xa142`. `0xa146` loads counter 4; `0xa14a` doubles it; `0xa14e` AUIPC and `0xa152` add -1542 yield base `0x1ab48`; `0xa156` adds offset 8; `0xa158` is `lhu` at `0x1ab50`, two bytes. Stop at the read; no claim about read value or subsequent behavior.

## Required assumptions and limits

Assume the indirect call returns normally with usable `sp`/`gp`, the synthetic bytes and counter as specified after its effects, and the two verified leaf routines return normally with their memory reads as modeled. Assume aligned, little-endian accessible stack, coherent address mapping and readable load address; no traps, interrupts, concurrent writes, or MMIO side effects during the interval. Assume relevant stack, GP bytes, leaf addresses, call slot, code and read window do not alias in ways that invalidate the simultaneous state or stability. In particular the indirect target may modify any of these before return: treating values as *post-call* avoids asserting its unknown effects. Neither writer provenance nor reachability of counter 4 is established. Hash/window checks and this simple model do not independently prove the transcribed instruction semantics or model completeness. `nonalias`, `stable_memory`, and return flags are assumptions, not measured facts. When unequal, the checker deliberately reports outside modeled edge, rather than claiming the alternate path cannot reach the read.

Negative tests cover input integrity, equal/unequal edges, both zero-branch outcomes, range boundaries, selector values, counter 0..3 and missing assumptions. Existing files and firmware are never written. No commit or push.
