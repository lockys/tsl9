# 0x1473c conditional successor: static evidence

This experiment reads the actual `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (image base `0x8000`) and exact formal source `src/native/receive/ota_dispatch_1471a.inc`. Their full SHA-256 values are respectively `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` and `3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1`. Both are re-read and hashed before and after analysis, including argument, hash and decoding failures. The complete literal assembly block must occur exactly once; hash pins additionally require the entire source to be exact. Source mutation tests operate on in-memory bytes only.

At `0x14738`, little-endian bytes `ef 40 ef b1` encode JAL x1 with signed displacement -48354, target `0x8a56`, and link `0x1473c`. **If** that callee returns there and the bytes are reached as instructions, the first transfer is at `0x1473c`: bytes `b1 ba`, halfword `0xbab1`, C.J displacement -1700 (`-0x6a4`) to `0x14098`. Source expresses this as `.Ldispatch23-0x682`, where the label is at `0x1471a`. The CJ fields are manually mapped in the decoder and encoder; literal bytes, displacement, target and encoding are independently fixed expectations. Reachability and callee return are unknown. This is not evidence of runtime behavior, equivalence, or a callee contract.

Tests cover all individual bits of both actual words, including exact guard rejection, opcode rejection and changed CJ immediate/target, source block mutations, signed C.J endpoints and PC wraparound. There is no target execution, ISA simulation, compiler, hardware use, or modification of source and existing artifacts.

Run from this directory with indexed Python `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`:

```
python -B -m unittest -v
python -B -O -m unittest -v
python -B ledger.py
```

The CLI emits JSON with both full hash observations. It always exits 1 with global `passed: false`, even on a bounded pass; unknown arguments also fail closed. `bounded_passed` is only the narrow static result.
