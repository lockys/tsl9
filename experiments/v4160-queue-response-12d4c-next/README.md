# Queue response window: offline selected-instruction model

This is a **partial, hand-written instruction model**, not an independent CPU, emulator, hardware verification, or a claim about real provider behavior. No device is used. It builds on `experiments/v4160-queue-return-12d76-next/`, which separately models a hypothetical return from the later call.

The input is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, mapped at 0x8000, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The model checks both the full digest and exact selected bytes in [0x12d4c, 0x12d76); an alternate digest is intended only for negative in-memory mutation tests. Supplying it weakens whole-image identity: any image matching that caller-supplied digest can pass, even if bytes outside the selected window differ. Changed selected instructions are still rejected. The model itself invokes no assembler.

| PC | Selected operation |
|---|---|
| 12d4c | lbu a4,14(sp) |
| 12d50 | li a5,85 |
| 12d54 | bne a4,a5,12cee |
| 12d58 | lw a5,76(s3) |
| 12d5c | addi a0,sp,20 |
| 12d5e | li a2,12 |
| 12d60 | addi a1,sp,8 |
| 12d62 | jalr ra,a5 (target low bit cleared; link 12d64) |
| 12d64 | li a5,86 |
| 12d68 | addi a0,sp,20 |
| 12d6a | sb a5,26(sp) |
| 12d6e | sb zero,31(sp) |
| 12d72 | jal ra,12a08 (link 12d76); stop before callee |

Reject stops at 0x12cee. On acceptance, the opaque synthetic callback receives mutable copies of the register and sparse byte-memory state at the indirect call; its return to 0x12d64 is assumed, not executed or verified. It may inject register and memory changes; the entire resulting mapping is validated, including required registers, 32-bit register values and addresses, and byte values. Later operations use the injected SP, and a1/a2 are not presumed preserved. The ordered write ledger contains only the two modeled post-provider stores; callback mutations are reflected in memory but not in that ledger. Reads require explicitly mapped bytes, little-endian; arithmetic wraps to 32 bits. No stack alignment, memory permissions, traps, provider internals, or calling convention are modeled.

Run from repository root (the `-B` avoids bytecode writes outside the requested directory):

```
python -B experiments/v4160-queue-response-12d4c-next/test_model.py
python -B -O experiments/v4160-queue-response-12d4c-next/test_model.py
python -B experiments/v4160-queue-response-12d4c-next/model.py
python -B experiments/v4160-queue-response-12d4c-next/test_static_disassembly.py
python -B -O experiments/v4160-queue-response-12d4c-next/test_static_disassembly.py
```

The static disassembly test invokes local `rasm2` with `-s` (never `-o`) and compares all 13 original instructions against a separate mnemonic ledger, including two immediate mutations. The default executable is the tool-index path; `TSL9_RASM2` can select another executable. A missing tool or different output format fails the test. This is independent static decoding, not independent execution or proof of provider behavior.
