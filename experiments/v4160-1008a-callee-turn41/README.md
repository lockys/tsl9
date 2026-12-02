# 0x1008a bounded static evidence

The pinned V4.1.60 BIN is mapped at 0x8000. Its instruction at 0x14716 is `jal x1, 0x1008a`; x1 is set to 0x1471a. The pinned source has the corresponding exact instruction and relocation marker. Return to 0x1471a is conditional on reaching this call and on x1 remaining unchanged; this is not a runtime trace.

| PC | bytes | decoded fields | static architectural meaning |
|---|---|---|---|
| 1008a | 97c7ff1f | auipc x15, 0x1fffc000 | x15 = PC + 0x1fffc000 = 0x2000c08a |
| 1008e | 9387e7f1 | addi x15, x15, -226 | x15 = 0x2000bfa8 |
| 10092 | 8843 | c.lw x10, 0(x15) | read 4 bytes at 0x2000bfa8 into x10 |
| 10094 | 8280 | c.jr x1 | transfer to x1 & ~1; first control transfer, stop |

The load's memory contents and resulting x10 are unknown. Entry registers other than the call-established x1 are unknown; x15 is overwritten and all other registers are unchanged within this straight-line prefix. Memory is read, not written by these instructions. No claim is made about mapping, alignment faults, interrupts, concurrent modification, callee invocation, actual return, or later instructions. This is static decoding, not emulation or target execution.

`probe.py` checks exact full BIN and source SHA-256 before and after all outcomes, independently checks literal instruction fields and the source marker, and outputs JSON. `passed` is deliberately always false and every CLI outcome exits 1: static evidence is not end-to-end proof. The inline decoder supports only the instruction forms needed here and rejects unsupported encodings; it is not a complete RV32IMAC decoder.

Run with the indexed Python interpreter: `python -B test_probe.py` and `python -B -O test_probe.py`. Tests mutate actual encoding bytes and check decoded operand changes and precise rejection, plus source marker and CLI checks. No compiler, target, or hardware is used.
