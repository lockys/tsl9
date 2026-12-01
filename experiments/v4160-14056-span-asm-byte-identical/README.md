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

`symbolize_span.py` rewrites the hardcoded references into symbolic ones:

- **119** `.4byte` external jumps → `jal ra, s_<target>`.
- **17** `auipc`/lo PC-relative data-pointer pairs → `auipc rd, %pcrel_hi(s_<target>)` +
  `<lo> … %pcrel_lo(<auipc-label>)` (the `%pcrel_lo` references the auipc's own label). These are
  the absolute pointers into RAM (`0x2000C794/96`) and image/ROM data (`0x13F88`, `0x13DD4`,
  `0x1A6A4` = the B0 vehicle-status jump-table base, `0x8E18/960E/9508/99E8`).
- **64** distinct external symbols in total (some targets are shared by a jump and a pointer).
- The **1** compressed external jump (`c.jal 0x14cc8`) is **kept literal** — a compressed jump's
  ±2 KB displacement can't be resolved at assemble time (same reason the originals were literals).
  This is the only remaining hardcoded reference in the span; documented, not converted.
- External targets are supplied at **link time** via `externals.defsym`
  (`ld.lld @externals.defsym`), NOT as in-`.S` `.set`/ABS symbols. An ABS symbol would be resolved
  by the assembler against the section-local (0-based) PC and emit no relocation → wrong
  displacement; leaving them undefined makes the assembler emit `R_RISCV_JAL` / `R_RISCV_PCREL_*`,
  which lld resolves against the final `0x14056`-based address.

### Verification (`verify-sym.sh <llvm-bin-dir> <ID-2966-V4.1.60-decoded.bin>`)

- **Part A — byte identity:** the symbolized span assembles+links to the **exact** original
  `0x14056..0x14C8A` bytes → `A: SYMBOLIZED-IDENTICAL (3124 bytes)`
  (sha256 `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`, same as the literal
  span). So symbolization does not change the firmware; the official zero-opaque build (which uses
  the `src/native/receive/*.inc` fragments, not this file) still reproduces `0ee64183…` unchanged.
- **Part B — modifiability:** inserting one `c.nop` mid-function links cleanly to **3126 bytes**;
  the first external jump, shifted `0x14094`→`0x14096`, **still targets `0x9c4a`** (`B: … jumps
  auto-adjusted`); and the B0 jump-table pointer (`auipc a4`), whose `addi` immediate recomputed
  `0x188`→`0x186` across the shift, **still resolves to `0x1A6A4`** (`B: auipc data pointer still
  -> 0x1A6A4 …`). Both control flow and data pointers auto-adjust.

### Full-image drop-in (`build-full-image-symbolized.py`)

`build-full-image-symbolized.py --tool-dir <llvm> --bin <decoded.bin> --out <dir>` composes the
whole 76,800-byte image from the two sealed source spans **plus the assembled `span14056_sym.S`**
for the `0x14056` region, and verifies it equals the real decoded BIN:

```
c   0ee64183…  equals_original_bin=true
cpp 0ee64183…  equals_original_bin=true
```

So the symbolized span is not just an independent cross-check — it is a **byte-exact drop-in** for
the official build's `0x14056` region (`drop_in_equivalent: true`), i.e. a production-equivalent,
**modifiable** source of record for that span.

### Scope / caveats

- The span's hardcoded references are now fully symbolized **except the 1 compressed `c.jal`**
  (kept literal; documented above). The span has **no data jump tables** (the dispatcher uses
  compare-branch ladders).
- The inserted-variant image is a **mechanism proof, not a functional image** — a real edit would
  still need to preserve the 1 literal `c.jal` and whatever register/ABI contracts the shifted code
  depends on. Semantics, hardware behaviour and flashability remain unproved. Offline static only;
  the BIN was never executed, no hardware accessed.
