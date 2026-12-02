# 0x105d0 ISO C shaping turn

Local experiment only; no formal or whole-firmware equivalence claim. The reference is the 28 bytes at [0x105d0,0x105ec) in the pinned 76800-byte decoded image (SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`), base 0x8000. The verifier checks the hash and all reference bytes.

`leaf.c` contains eight strictly ISO C11 expression/control-flow variants, also compiled as C++17 with C linkage. They explore raw and boolean switches, branch polarity, multiple returns, signed/unsigned locals, explicit boolean comparison, and short-circuit expressions. No asm, builtins, opaque values, or witnesses. Compiler section placement comes from `-ffunction-sections` and a linker script, not a source attribute. Each reads byte 7 first; only if zero reads the halfword at offset 8; only if that is zero reads byte 10. Returns one iff all three observed values are zero. This is a source-level argument, not a proof of complete target equivalence.

Assume valid pointer arithmetic and readable volatile character accesses on the traversed paths. At offset 8 there must be a suitably aligned live `unsigned short` object, accessible under C effective-type and C++ object-lifetime and aliasing rules; a mere byte array does not establish this. Assume `unsigned short` is 16 bits for this target, no data races, and accesses complete normally. Volatile does not establish atomicity, synchronization or actual MMIO properties.

## Reproduction and observations

```
python -B experiments/v4160-105d0-c-shaping-turn/verify.py
python -OB experiments/v4160-105d0-c-shaping-turn/verify.py
```

Both runs completed all 16 candidate builds and the negative control, with intentional global `passed:false`, exit 1. Clang/LLD 18.0.2, RV32IMAC_Zicsr ILP32, `-Oz`, `--no-relax`; C11 and C++17 use the same ABI. All eight in both languages produce 26 bytes against reference 28, first difference offset 1 (VA 0x105d1), no match. Variant 1 has different bytes from the other seven, but the same size and first difference. No `-O1`/`-O2` results are implied.

The historical negative control was invalid: it called `need(False)` itself and did not check a semantic counterexample. The replacement compiles and links a constant-zero mutant, checks its complete linked code is `li a0,0; ret`, and runs the same full-section comparison used for candidates against the original reference. Its explicitly checked result is a size mismatch (4 versus 28 bytes, first differing byte at offset 0). A separate synthetic same-size alteration exercises the byte-mismatch classification; it is not a compiled mutant. Since the original candidates also mismatch, this negative control demonstrates only the bytes guard, not a semantic oracle.

Separately, human static reasoning gives a counterexample: with all three values zero the stated source contract requires 1, while constant zero returns 0. The verifier does not evaluate or reject this semantic counterexample. Candidate volatile sequencing was reviewed in source, not dynamically measured.

The verifier checks ELF identity, section, symbol, relocation restrictions, RX mapping, ownership, and full byte equality; this is not a general adversarial ELF parser. It uses a fresh temporary directory, a whitelist child environment, 30-second subprocess timeout, and before/after tool hashes. Hashes record identity, not provenance; trusted host tools and filesystem are assumed. Windows timeout may not terminate descendant processes. It invokes only the named compiler, linker, and readelf, never prior helpers, target code, hardware, or old runs; no formal `src` files are changed.
