# 0xd048 ordinary C variants (offline)

`src/native/receive/state_leaf_reads.c` and the ten BIN bytes at `[0xd048,0xd052)` are the reference from turn 11. The formal operation is a **byte** load, not a word load: AUIPC at 0xd048 plus -259 gives 0x2000bf45. Reading a wider aligned word and extracting a byte would add alignment, endianness, access-width and side-effect assumptions and is deliberately not done. No target, ISA emulator or hardware is executed.

Three ISO C11/C++17 source variants express exactly one volatile `uint8_t` read, with direct return, local pointer/value, and unsigned OR-zero respectively. No asm, attributes or GCC builtins are used. This is conditional on the implementation defining the integer-to-pointer conversion to address that object, providing `uintptr_t` and `uint8_t`, and allowing a readable live volatile `uint8_t` object at that address (including C effective type / C++ object lifetime and aliasing requirements), correct alignment, no fault, and suitable ABI and volatile access behavior. These are platform assumptions, not consequences of ISO C/C++; no pointer arithmetic across objects, signed shift, signed overflow, union punning, endian extraction, or wider word access is used. The semantic comparison is not a proof about actual hardware or original source provenance.

Run from the repository root:

```
python -B experiments/v4160-d048-c-variants-turn14/verify.py
python -OB experiments/v4160-d048-c-variants-turn14/verify.py
```

Each variant is compiled for both languages with pinned Android NDK clang, linked by pinned LLD with `--no-relax` at 0xd048, and the complete executable RX mapped section is compared against the pinned BIN. Local results for all six: **MISMATCH**, candidate size 10, bytes `37c50020034555f48280`; BIN size 10, bytes `17f5ff1f0345d5ef8280`. The independently compiled address-shifted semantic mutant produced `37c50020034565f48280` in all six cases and was rejected by exact comparison to the candidate. Actual linked ELF byte mutations and object/ELF mapping mutations exercise the guard; these are negative tests, not an independent semantics oracle.

The separate external-symbol PIC witness checks that actual linker GOT relocation output changes with the symbol address; it is diagnostic only and never supplies candidate bytes or participates in comparison. The local ELF parser checks section identity, mapping symbols, load mappings, address, RX and bounds; it is intended for local compiler output, not hostile arbitrary files. Input, tool hashes and restricted subprocess environment are checked; temporary files are unique and cleaned. Pins are local regression anchors, not independent authenticity evidence. Both normal and optimized Python runs intentionally report top-level `passed: false` and exit 1 even when all bounded checks complete. No formal source, original BIN, previous experiment or target is modified.
