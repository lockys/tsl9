# 0x14682 branch: differing segment only

Offline static comparison of the actual `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (base 0x8000) and independently pinned full source annotation `src/native/receive/ota_dispatch_1467a.inc`. Both whole-file SHA-256 values are checked before and after analysis. The annotation is not decoded as binary. Errors, including post-check failures, suppress all partial analysis output.

At 0x14682, `bne x13,x14,0x14696` has unknown outcome. Taken reaches the join directly and performs none of the differing segment's operations. Conditional on fallthrough **and successful completion**, sequential instruction decoding establishes these effects before the join:

| PC | instruction | memory | destination |
|---|---|---|---|
| 14686 | lbu x15,45(sp) | read 1 byte at sp+45 | x15 |
| 1468a | lbu x14,44(sp) | read 1 byte at sp+44 | x14 |
| 1468e | c.slli x15,8 | none | x15 |
| 14690 | c.or x15,x14 | none | x15 |
| 14692 | andi x15,x15,1023 | none | x15 |

There are no memory writes in this segment. Its conditional dataflow is `x15 = ((zext8(mem[sp+45]) << 8) | zext8(mem[sp+44])) & 1023`, `x14 = zext8(mem[sp+44])`; this is not an unconditional claim across paths. The prior external slot may modify arbitrary memory. No actual values, branch outcome, reachability, valid memory, or fault-free execution are inferred. The static walk checks instruction lengths, exact decoded operands, branch edges, and the 0x14696 boundary; unsupported instructions or any intervening branch fail closed. Instructions at or after the join are excluded.

The limited decoder extracts fields inline from instruction bits; it is not a general disassembler. No target execution, emulation, hardware or compilation is involved. `passed` is always false and the CLI exits 1, including with Python `-O`; `bounded_passed` describes only this static check.

Run `python experiments/v4160-opaque-14682-branch-effects-turn28/survey.py` and `python -m unittest discover -s experiments/v4160-opaque-14682-branch-effects-turn28 -v` (also with `python -O`). Tests mutate individual real operand bits, check decoding and rejection, and cover both pins, post-checks and CLI behavior.
