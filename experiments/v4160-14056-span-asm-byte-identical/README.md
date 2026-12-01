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

## Zero-opaque official build (goal achieved)

Investigation of `scripts/build-v4160-source-candidate.py` showed the 0x14056 span is **already
reconstructed from genuine compiled source** — the byte-exact `.inc` fragments in
`src/native/receive/` (`ota_entry_14056.inc`, `ota_more_140a6.inc`, `ota_epilogue_14098.inc`,
and the `dispatch*.inc` set), compiled + linked at 0x14056 by `scripts/source-ota-epilogue.py`.
The `src/native/tx_candidate/full-image-payload.json` blob is only a *verification oracle*; the
image's span bytes come from source. No sealed manifest actually contained the span opaquely.

`scripts/build-v4160-zero-opaque.py` assembles the whole 76800-byte image purely from source
(sealed source spans + the 85 compiled fragments) and verifies it against the **real decoded
BIN**, using **no** `full-image-payload.json`:

```
python scripts/build-v4160-zero-opaque.py --tool-dir <llvm-bin> \
    --bin firmware-downloads/.../ID-2966-V4.1.60-decoded.bin --out <new-dir>
# -> passed:true  opaque_payload_bytes:0  full_image_payload_json_used:false
#    c/cpp sha256 = 0ee64183…  equals_original_bin:true
```

`span14056.S` (this directory) is an independent single-unit assembly cross-check that the same
span is source-reproducible. Both confirm: the official-equivalent build reproduces the firmware
byte-for-byte with zero opaque payload. (semantics/hardware/flashability remain unproved, as
before; this is offline byte-fidelity only.)

## Stage-3 PoC — symbolize the hardcoded control flow (FIRMWARE-MODIFICATION-PLAN 階段 3)

Goal of plan stage 3: turn address-bound sources into symbol-linked ones so code can be
inserted/removed and all addresses auto-adjust, while an unmodified rebuild stays byte-identical.
This directory is the single-segment proof of concept.

What was hardcoded in `span14056.S`: intra-span branches already use local `a_<addr>` labels
(the assembler computes them), but every jump whose target is **outside** the span was emitted as
a literal `.4byte/.2byte` with the decoded form in a comment, e.g.
`a_14094: .4byte 0xbb7f50ef /* jal ra, 0x9c4a */`. A literal is byte-exact but frozen: move any
earlier instruction and the offset no longer reaches `0x9c4a`.

`symbolize_span.py` rewrites those into real symbolic jumps:

- **119** `.4byte` external jumps → `jal ra, s_<target>` (56 distinct external symbols).
- The **1** compressed external jump (`c.jal 0x14cc8`) is **kept literal** — an ABS/compressed
  jump's ±2 KB displacement can't be resolved at assemble time (same reason the originals were
  literals). Documented, not converted.
- External targets are supplied at **link time** via `externals.defsym`
  (`ld.lld @externals.defsym`), NOT as in-`.S` `.set`/ABS symbols. An ABS symbol would be resolved
  by the assembler against the section-local (0-based) PC and emit no relocation → wrong
  displacement; leaving them undefined makes the assembler emit `R_RISCV_JAL`, which lld resolves
  against the final `0x14056`-based address.

### Verification (`verify-sym.sh <llvm-bin-dir> <ID-2966-V4.1.60-decoded.bin>`)

- **Part A — byte identity:** the symbolized span assembles+links to the **exact** original
  `0x14056..0x14C8A` bytes → `A: SYMBOLIZED-IDENTICAL (3124 bytes)`
  (sha256 `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`, same as the literal
  span). So symbolization does not change the firmware; the official zero-opaque build (which uses
  the `src/native/receive/*.inc` fragments, not this file) still reproduces `0ee64183…` unchanged.
- **Part B — modifiability:** inserting one `c.nop` mid-function links cleanly to **3126 bytes**;
  the first external jump, shifted `0x14094`→`0x14096`, **still targets `0x9c4a`**, and intra-span
  branches now point at the shifted `a_1408e` label (`0x14090`). All jumps auto-recomputed →
  `B: INSERT+2 LINKS …`.

### Scope / caveats (bounded next steps)

- This PoC symbolizes **control flow** only (the plan's 「分支偏移／跳表」). The span has **no data
  jump tables**.
- **17 `auipc`/`addi` PC-relative pairs** that form absolute RAM data pointers (`0x2000xxxx`) are
  **not yet symbolized**; after a shift they would point wrong. Converting them to
  `%pcrel_hi(sym)/%pcrel_lo` against absolute RAM symbols is the next bounded sub-task.
- The inserted-variant image is a **mechanism proof, not a functional image** (the 17 pairs + the
  1 literal `c.jal` would still need handling for a real edit). Semantics, hardware behaviour and
  flashability remain unproved. Offline static only; the BIN was never executed, no hardware
  accessed.
