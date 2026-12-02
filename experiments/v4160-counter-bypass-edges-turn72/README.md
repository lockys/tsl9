# V4.1.60 counter bypass edges — static evidence

Run from any directory (Python 3):

```text
python -I -B experiments/v4160-counter-bypass-edges-turn72/proof.py
python -I -B experiments/v4160-counter-bypass-edges-turn72/test_proof.py
python -I -OB experiments/v4160-counter-bypass-edges-turn72/test_proof.py
```

The default input is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at base 0x8000. The input is pinned by length 76800 and SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. `--bin PATH` allows checking another file without changing the pin. JSON contains three independently read pre/actual/post snapshots, each with hash, size, and four bytes before, at, and after each instruction. Read failures remain visible in the report. `local_checks_passed` is true only when all three complete reads match the pin and each other and both local edge checks pass. The overall `passed` is always false and the CLI always exits 1, including when these bounded checks pass; they do not establish the broader claim.

The 32-bit little-endian raw branch fields are checked independently alongside exact bytes. At 0xA0EA, `63 86 a7 10` has opcode 0x63, funct3 0 (equal), rs1 15 (a5), rs2 10 (a0), signed displacement +268, yielding 0xA1F6. At 0xA1F6, `e3 9f 07 f0` has opcode 0x63, funct3 1 (not equal), rs1 15 (a5), rs2 0 (zero), signed displacement -226, yielding 0xA114. The immediate is reconstructed from instruction bits 31, 7, 30:25 and 11:8, then sign-extended from 13 bits. These are branch predicates, not observed register values.

Tests call the pure branch decoder directly on every single-bit mutation of each instruction, independently of both the exact-byte guard and hash gate. They compare all decoded fields with a separate reference and verify opcode mutations are rejected. They also exercise actual CLI bounded-check success, missing input, and a hash mismatch with both local edges intact under both interpreter modes, checking the exact JSON output and exit status.

**Limits:** This establishes only these two encoded, conditional static edges in the pinned image. It does not establish that either condition holds at runtime, that the edges compose into a feasible control-flow path, or any full path to 0xA146. No target execution, ISA simulation, compiler, or hardware is involved. Repeated reads detect differences seen by these reads; they are not an atomic filesystem snapshot or protection against adversarial concurrent changes.
