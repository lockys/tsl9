# Release counter continuation — offline candidate

This extends the genuine entry call chain in `heap_release_flag_branch.py`, not an isolated jump into the fragment. It runs only when the previous branch falls through for flag `0x8001`; inequality and earlier bounded stops do not access the counter. Both paths stop **before** `0x2000016c`. The inherited chain handles at most one list iteration and requires nonzero a0; its existing early-stop and fault limitations apply.

| PC | bytes | operation | effect |
|---|---|---|---|
| 2000015e | 37 36 00 20 | lui a2,0x20003 | a2 = 0x20003000 |
| 20000162 | 03 47 46 fa | lbu a4,-92(a2) | read one unsigned byte from 0x20002fa4 |
| 20000166 | 05 07 | c.addi a4,1 | RV32 addition; 255 becomes 256 in a4 |
| 20000168 | 23 02 e6 fa | sb a4,-92(a2) | write low 8 bits; 255 wraps to 0 |

Effective addresses and arithmetic wrap modulo 2^32. Byte accesses need no stronger alignment; reads must return exactly one byte. Synthetic memory defines mapping, aliases and fault policy. A fault leaves PC at the faulting instruction, excludes it from the trace, and preserves prior register/memory effects; write atomicity is provided by the supplied memory implementation. The machine exposes all 32 registers, PC and committed instruction trace, and memory implementations may expose attempted events. The fixed full 212-byte identity ledger is independently compared before the inherited digest and instruction checks, including when the caller substitutes a recomputed digest.

The earlier `f2 23` at 0x20000154 is interpreted as `qk.c.lhu a2,6(a5)` **only under the Xwchc hypothesis**; standard C decoding differs. Installed mapping, physical ISA profile, and actual hardware behavior are not established. No device, physical MMIO, network or target execution is involved. The synthetic memory address called a port in earlier stages is not a physical access.

Validation from this directory (bytecode output disabled):

```
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_heap_release_counter_step
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_heap_release_counter_step
```

The test module contains **5 test methods** (with multiple subcases), not the previously reported 9: the earlier count included 5 imported fixture `TestCase` methods. The 212 identity mutations flip the least significant bit once at each byte position and recompute the digest; they do not cover every bit or every possible mutation. Full-machine word-read tests inject 3- and 5-byte results at the entry port, both prefix reads and loop read, exercising the inherited `bounds.CheckedMemory` wrapper and checking fault PC, prior trace, all registers, events and memory.

The successful alias fixture redirects only accesses whose logical address is the counter to byte `0x1006`, the low byte of the already-read flag; its events record logical addresses. It is a deliberately narrow synthetic alias, not a general bus alias or hardware claim. The counter write-fault fixture records the attempted write then raises **before** changing memory; it does not test a backend that partially mutates before raising. Other coverage includes both branches, byte rollover, counter read faults and early stop. No new firmware binary is produced.
