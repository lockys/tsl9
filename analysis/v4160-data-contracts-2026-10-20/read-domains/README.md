# Current local data-read domains and BF88 limits

PASS for the stated offline evidence. The original ID2966 source is SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`,76800B, base8000, end1AC00. The authoritative baseline receipt is `experiments/tsl9-v4160-startup/build/data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85/verification.json`, SHA256 `acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865`:598 allocations,6672 RELA,25 UND. Actual C11/C++17 object SHA256 is `a5c2562dc80f12699932222e36014ca3a0fe61423404d685d41bfc14cb9ddcc2`. Both actual objects, original code bytes, source-field records and known ingress are reopened; no target is executed or emulated.

## Two locally closed readers, one shared432B carrier proposal

The original774B C94E..CC54 code contains a shared LBU atCB32. Its base and row expressions differ by the CB14 branch, so a single undifferentiated index assumption would be incorrect.

On the CB14 high-bits-zero path, CAFA samples packet4, CB02 sets `a3=(packet4+1)&15`, and CB04/CB06 retain its original upper nibble with that new low nibble. CB0C's a4 is zero on this path. The middle-bit test selects a4=0 or10, then CB1C/CB20 samples `packet5&15`. CB24 scales their sum by16, CB26 forms19ED8, and CB2E/CB30 add the row and a3. The possible read offsets are exactly0..415,416B.

On the nonzero-high-bits path, CC3E..CC48 instead computes row `(updated_packet4>>6)+(middle_bits_nonzero?3:0)`. Since the high-bits branch is nonzero, rows are1..6; a3 remains0..15 from CB02. CC4A forms1A018 and CC52 jumps into the same CB2E/CB30 read tail. Its observed offsets are exactly16..111,96B. Both masks act before their reads; no writer-lifetime assumption is used.

`local-read-proof.json` contains the complete original local CFGs, per-case restricted dominators, raw operands, finite bitvector calculations and all actual canonical HI/own-LOW records. All598 captured code allocations and both modes'6672 RELA are scanned. The only external represented/raw control entries are150EA→C94E and150CC→CEDC. No other HI/R32 materialization, any of534 relative-table targets, or either self-PC dispatch domain supplies a mid-body entry into these families. LOW anchors are recorded with their own section roles, not counted as executable entrances. Arbitrary dynamic or unrepresented entries remain unknown.

The first reader covers[19ED8,1A078); the second covers[1A028,1A088). Their exact union is[19ED8,1A088),432B, with no current598 storage overlap. `minimal_carrier_proposal` contains every original byte and SHA256 `fd9ca8e8f8b246079e4f10cb2c765269cefe893f6a6c7887e16268ce2b054dd9`. A minimal prospective representation is one read-only PROGBITS/flags2/alignment1 observed-byte OBJECT432, with original canonical GLOBAL NOTYPE,size0 views at offset0 for19ED8 and offset320 for1A018. This is not an original C whole-object claim, and this folder generates no provider.

The secondary path leaves its base in a4 after CB32; the proof checks the subsequent known use. CC38 stores the loaded byte, then C9A6 calls actual12A08. Helper81AA only samples another byte and returns. Depending on that result, original12A16 overwrites a4 with a packet LHU, or helper821E overwrites it at8224 before an opaque call. No guessed caller-clobber ABI replaces those raw checks.

## Three source gaps remain

| Base / read | Conservative first-read requirement | Original source available | Missing | Status |
|---|---:|---:|---:|---|
|1A078 / CF5A LBU|4096B|2952B|1144B|Keep UND|
|1AAE8 /17844 LW|1024B|280B|744B|Keep UND|
|1AB48 / A158 LHU|512B|184B|328B|Keep UND|

At CF5A the address row is a4, shifted atCF3E. Static reaching definitions show a4 comes from fresh CF0A LBU or CF7A's zero constant. CF7C's AND7 writes a3, which is used to update packet bits; it does not limit that a4 row. CF44 separately masks the low-nibble index before its read. Thus `16*fresh_U8_a4+((fresh_packet4+1)&15)` spans0..4095 and requires bytes through1B078. The absent[1AC00,1B078)1144B is not fabricated.

Although the432B union happens to include the first16B at1A078, the proposal explicitly excludes its canonical symbol. Capturing bytes for two complete observed domains must not erase this third reader's unresolved4096B obligation merely because its base falls inside another carrier.

For1AAE8 and1AB48, the prior complete writer/domain evidence is referenced and the current raw loads, scales, read widths and actual canonical HI/LOW records are checked again.17832 samples a fresh U8 and17836 scales by4 before17844 LW; REM7/writeback later does not establish a first-index lifetime invariant. A146 samples U8 at GP+176 and A14A scales by2 before A158 LHU; an earlier other-path AND3 is not a bound on this new sample. No new raw condition justifies narrowing either old gap. No zero fill, borrowed version bytes or inferred tail is supplied.

## BF88 finite state review

`bf88-review.json` separately inspects current represented HI/own-LOW operands in numeric2000BF84..BF8B, explicit local state-base aliases and the named setter/consumer paths. This is a finite operand/alias scope, not a full-image or arbitrary-pointer writer proof.

The known setters store pointers to BF88 at EFB8 or F004, and branch-specific limits17/17/53 to BF86 at EFC6. The EE30 consumer freshly loads U16 counter BF84 and U16 limit BF86, tests unsigned `counter<limit`, then loads pointer BF88 through state-base+4 and reads `LHU(pointer+2*counter)`. Without a lifetime invariant, the local sampled counter can be0..65534 when a read occurs; a fixed source pointer could require131070B. Conditional34/34/106B per-pointer extents only apply if each selected pointer/limit pair remains unchanged and coherent. They are not global carrier proofs.

There is a concrete opaque alias: F0B0/F0B4 obtains t1 from ROM slot40048; F0BC/F0C0 sets a0=2000BF84, with a1=0 and a2=12; F0C4 jumps through t1. The arguments resemble a familiar memory operation, but the resident body, ABI and write range are unknown. The state-base pointer is passed to that unknown target, so the represented direct pointer stores cannot be described as all lifetime writers. Indirect/wider copies, IRQ updates, arbitrary caller aliases and uncaptured code remain outside this proof. No actual bad runtime access or particular ROM memory effect is claimed. All three source canonicals1A430/1A454/1A478 remain UND; no new carrier is proposed for them.

## Frozen files and replay

The critical reader core was fixed before the separate BF88 work:

- `local-read-proof.json`: `02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d`
- `prove-local-reads.py`: `ffbd9abbbc5f08d24e0ba309701659fc1df9bfa6bf4ae1ef5d4354e729d533e2`

Offline replay from the original retained W snapshot:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/prove-local-reads.py
python -X utf8 -B apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/review-bf88.py
```

The scripts parse retained actual ELF/raw bytes, extract only named helper functions via AST, and invoke local r2 disassembly. No CPU stepper, target execution, emulation, network, hardware, flash, native provider, generic/ROOT/D edit or old-seal mutation occurs. Historical paths/hashes are replay dependencies. `seal.json` freezes this folder after read-only verification. Original input-memory validity, ordinary register/context behavior, unrepresented dynamic entries, runtime mutation, full firmware completeness and hardware/OTA remain separate obligations; readiness/BIN flags stay false.
