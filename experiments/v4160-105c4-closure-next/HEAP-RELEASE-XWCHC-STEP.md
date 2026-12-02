# Conditional release step at 0x20000154

Offline only. The inherited checked carrier → conditional copy → immutable 212-byte heap and real entry-to-range call chain are unchanged. `evidence-v1.json` in `experiments/tsl9-resident-heap-core/` identifies RAM PC `0x20000154`, flash source `0x403c4`, size 2 and bytes `f2 23`. The bytes are independently pinned against the checked heap, not accepted from the descriptive opcode alone. The inherited bridge verifies the carrier, mapping and full evidence byte continuity. This remains a candidate image and conditional mapping, not a device observation.

The same little-endian word `0x23f2` has competing interpretations:

* Conditional Xwchc: `qk.c.lhu a2,6(a5)`; the local bit-field derivation in `experiments/tsl9-original-RF-reset-path/derive-v1.py` maps the two compressed register fields to x12 and x15 and the unsigned offset to 6. This establishes a candidate decoder, not proof that Xwchc is enabled.
* Standard RISC-V compressed D extension: `c.fldsp f7,280(sp)` (often printed as `fld ft7,280(sp)` in evidence). Quadrant 2 and funct3 001 select C.FLDSP; rd bits 11:7 are 7; immediate bits [8:6|5|4:3] come from instruction bits [4:2|12|6:5], yielding 280. See RISC-V unprivileged ISA specification, C extension, stack-pointer-based loads / C.FLDSP encoding (https://docs.riscv.org/reference/isa/unpriv/c-st-ext.html). It would load 8 bytes into a floating-point register from sp+280, not 2 bytes into a2 from a5+6. Availability depends on ISA/FP state; this model has no FP register file or complete FP exceptions and **does not execute** this interpretation. In standard mode the inherited chain runs only to the stop, with no access at that instruction.

Independent local static decoder check: `C:\Users\locky\Tools\radare2\bin\rasm2.exe -a riscv -b 32 -d f223` outputs `fld ft7, 280(sp)` (rasm2 6.2.4). This confirms a tool's standard interpretation of these bytes, not the target's enabled ISA or hardware behavior.

For Xwchc only, assuming the extension is enabled and a synthetic halfword access succeeds, effective address is `(a5+6) mod 2^32`, required two-byte aligned. The little-endian halfword is zero-extended into x12; other integer registers and memory stay unchanged, the instruction is appended to the committed trace, and PC stops at `0x20000156` before the next instruction. Reads are a single synthetic two-byte operation. Unaligned addresses fail before read; unmapped reads and wrong-width returns fail with PC and destination unchanged and no instruction trace commit. Previous instructions and events stay committed. This policy does not assert physical misalignment, MMIO, or trap behavior.

Tests cover original evidence/bytes and per-byte mutation with adjusted digest, actual-chain early tail, 0x144 loop, 0x148 loop and 0x150 tail through the new machine in both modes (complete events and trace, unchanged a2, no halfword read), zero/high-bit/max values, RV32 wrap, aliasing, standard non-execution, alignment, unmapped and short/long read faults. The alignment case injects a synthetic state at the reached boundary because the preceding word load constrains naturally reached a5 alignment. Run in this directory (disable bytecode writes):

```
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_heap_release_xwchc_step
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_heap_release_xwchc_step
```

No device, original BIN modification, or claim of real hardware execution is involved.
