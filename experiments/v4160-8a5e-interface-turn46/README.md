# 0x8a5e interface: bounded static ledger

## Evidence and boundary

Independently inspected the fixed `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`), mapped at VA 0x8000. A read-only RISC-V 32-bit r2 disassembly of 0x8a56 through 0x8a76 agrees with the separately consulted [0x8a56 fallthrough ledger](../v4160-8a56-fallthrough-turn45/README.md). The latter is prior evidence, not source correspondence. Assume instruction boundaries and arrival at 0x8a56: `addi x15,x0,1039` then `bltu x15,x13,0x8b6c`; 0x8a5e is its fallthrough when unsigned entry x13 <= 1039. No reachability is established.

## Conditional machine interface through the branch

Let S be x2 on entry to 0x8a5e, and F = (S - 32) mod 2^32. The following describes the decoded instructions in order, conditional on reaching each one and preceding accesses completing:

| PC | bytes | instruction and interface effect |
|---|---|---|
| 0x8a5e | `0111` | `c.addi x2,-32`: x2 = F |
| 0x8a60 | `22cc` | `c.swsp x8,24(x2)`: save entry x8 at F+24 = S-8 |
| 0x8a62 | `26ca` | `c.swsp x9,20(x2)`: save entry x9 at F+20 = S-12 |
| 0x8a64 | `4ac8` | `c.swsp x18,16(x2)`: save entry x18 at F+16 = S-16 |
| 0x8a66 | `4ec6` | `c.swsp x19,12(x2)`: save entry x19 at F+12 = S-20 |
| 0x8a68 | `06ce` | `c.swsp x1,28(x2)`: save entry x1 at F+28 = S-4 |
| 0x8a6a | `03d76109` | `lhu x14,150(x3)`: read unsigned 16-bit halfword at (entry gp + 150) mod 2^32, zero-extend into x14 |
| 0x8a6e | `2a89` | x18 = entry x10 |
| 0x8a70 | `3684` | x8 = entry x13 |
| 0x8a72 | `b284` | x9 = entry x12 |
| 0x8a74 | `ae89` | x19 = entry x11 |
| 0x8a76 | `6310a702` | `bne x14,x10,0x8a96`: compare the zero-extended load with full 32-bit entry x10; unequal → 0x8a96, equal → 0x8a7a |

All frame address arithmetic above is modulo 2^32. Each save is a four-byte store, not merely a register-preservation assertion. x1 (RA) itself is not modified by this block; its entry value is stored at F+28. If the preceding call was the conditional `jal` at 0x14738 described in the [entry ledger](../v4160-8a56-callee-turn43/README.md), x1 at target entry would be 0x1473c; arbitrary entry does not imply that value. This block neither returns nor restores those saves. x3/gp, x10–x13 are not written here. The written registers are x2, x14, x18, x8, x9 and x19; a write need not change the numerical value.

## Memory and interpretation limits

The actual GP and stack values are unknown. In particular the two bytes of the halfword read can overlap any saved-word byte, including the RA save: the stores precede the load, so an alias can affect x14 and the branch. Address ranges and byte overlap must be considered modulo 2^32; do not assume distinct objects or ordinary RAM merely from register names. Aligned successful word stores require suitable F+12, +16, +20, +24 and +28 addresses; an aligned halfword read requires even gp+150. Alignment alone does not establish mapping, permissions, successful completion, or absence of MMIO side effects and access faults. Misalignment behavior and faults depend on the execution environment; a fault may prevent later effects.

A simplified functional interface that ignores the frame stores or treats the loaded halfword as an independent input is valid only under explicit conditions: successful appropriate accesses, nonalias between the read and every relevant save, ordinary memory where required, and no observers (including interrupts, DMA or MMIO effects) for which those writes, ordering or intermediate register state matter. Such assumptions are not established by these bytes. The full architectural footprint still includes the stores even under nonalias; no equivalence beyond a specifically chosen observation boundary follows.

Any application to an old formal source is conditional: no correspondence between that source and this block has been established. This is static decoding and an interface accounting, not a claim of execution, target/ISA simulation, compilation, hardware behavior, whole-function equivalence, or edits to old source or `src/`.

Reproduction (read-only, local indexed tools; `pd` may print ABI aliases):

```text
C:\Users\locky\Tools\radare2\bin\rahash2.exe -a sha256 firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "e scr.color=false; s 0x8a56; pd 14" firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
```
