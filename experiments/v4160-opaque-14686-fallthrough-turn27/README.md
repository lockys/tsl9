# 0x14686 conditional fallthrough: static survey

`survey.py` reads the actual `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` (mapped at 0x8000) and independently pins the entire local annotation `src/native/receive/ota_dispatch_1467a.inc`. Both full SHA-256 values are checked before and after analysis. The annotation is not treated as the binary or used to decode it.

Conditional on fallthrough of the previously observed `0x14682 bne x13,x14,0x14696`, whose condition is unknown, the static patterns begin at 0x14686: two stack byte loads, shift/or/mask, a stack word load, masking and combining operations, and a stack word store at offset 68. The first subsequent control transfer is `0x146a8 jal x1,0xd4ea`; no target is followed. These are instruction patterns, not runtime values or proof of reachability, valid memory, or execution. The earlier unknown external slot may mutate memory and caller-saved registers; no preservation of such state is assumed.

The inline decoder deliberately supports only the instruction forms needed here and the prior branch. Unsupported encodings, lengths, truncation and instruction limits stop with `bounded_passed: false`; this is not a general disassembler. No target execution or emulation occurs. `passed` is always false and the CLI always exits 1 even on a successful bounded survey, including under `-O`.

Run from the repository root with Python 3:

```
python experiments/v4160-opaque-14686-fallthrough-turn27/survey.py
python -m unittest discover -s experiments/v4160-opaque-14686-fallthrough-turn27 -v
```

Tests compare every actual raw encoding and decoded operand, exercise operand/branch bit changes, invalid lengths and instructions, independent hash failures, and normal/optimized CLI behavior.
