# 0x14056..0x14C8A — byte-identical readable assembly (Direction B)

This is the opaque 3124-byte payload span the sealed source build currently splices verbatim.
`span14056.S` is a **readable RISC-V assembly** reconstruction of it that assembles + links at
base `0x14056` to the **exact original bytes**.

## Contents
- `span14056.S` — the assembly (1008 instructions). Readable mnemonics with explicit compressed
  (`c.*`) vs base forms; intra-span branch/jump targets are local labels `a_<addr>`;
  external-target jumps are emitted as the original literal `.2byte/.4byte` encoding with the
  decoded mnemonic in a comment (a compressed external jump's cross-section displacement is not
  known at assemble time, so a literal keeps it byte-exact).
- `generate_span_asm.py` — transform from `llvm-objdump -M no-aliases` output to `span14056.S`.
- `verify.sh` — assembles `span14056.S` and compares to the original span.

## Verification
```
bash verify.sh <llvm-bin-dir> <ID-2966-V4.1.60-decoded.bin>
# -> IDENTICAL (3124 bytes)
```
Verified with Android NDK r27 LLVM (`clang -target riscv32-unknown-elf -march=rv32imac
-mno-relax`, `ld.lld --section-start=.text=0x14056`, `llvm-objcopy`): the produced `.text` is
byte-for-byte equal to `ID-2966-V4.1.60-decoded.bin[0x14056..0x14C8A]`
(sha256 `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`).

## Status toward "zero-opaque official build"
Done: byte-identical assembly for the span (this directory).
Remaining: integrate `span14056.S` into the sealed source build (`scripts/source-build-support.py`
hash-pins the curated manifest; `build-v4160-source-candidate.py` hard-codes the opaque range
`0x14056..0x14C8A`) and drop that range from the opaque payload so the official build reproduces
`0ee64183…` with no 0x14056 carve-out. Tracked as the next phase.

Offline static analysis only; the BIN was never executed and no hardware was accessed.
