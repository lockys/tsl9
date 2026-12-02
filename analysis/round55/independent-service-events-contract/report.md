# R55 independent service-event review

Seven exact V4.1.00 Runtime bodies passed fresh r2/raw/canonical comparison:
352 instructions/992B. No new original table/data payload or downstream body was
read. The retained canonical-only candidate phase remains separately identified.

The independent Clang18 C11 and C++17 units both equal the parent's5,640B ELF
SHA6bfdab92125a217f670c053e57b1292a30762b0afd85ca98767a0cce5a1a1238.
Seven RET-only bodies compiled in both languages and were rejected with exactly
seven mismatches. GREEN proves12 rd1 JALs,22 exact I/S HI/LO pairs,56 relocation
records,9 undefined names,zero new RO/RAM. Own-AUIPC anchors, all opcode/register
bits and all unrelocated bytes are checked without broad immediate masks.

The missing1950C alias RED cases compiled in both languages, preserved all15 old
functions and failed only the new alias requirement. GREEN is6,656B SHA
06a15e518adaa0af34cd0718233be0c0aa1cce17140aac1176129ae43a5bd993:
the6B alias is strong GLOBAL/FUNC/HIDDEN with the exact same section/value/size
as the original private body. No duplicate function code is allocated.

The independent25-object C/C++ bundles match the parent's SHA exactly:
95,948B/2aa154971ee533eada4b2b13f3abe69191dcd4f3719590dfc22024e78090abef
and96,068B/5b738b3665ff15006b9d8f6892ffd7135621567983c705f45f43ca50fa2cb32e.
All247 old physical bodies/272 FUNC names and25 old hidden aliases retain their
bytes; new totals254 physical/280 FUNC names/26 hidden. Of24 prior raw objects,
23 retain SHA; only the BLE-services container changes to expose the new alias.
441B RO,82-word observed vector block/62 symbolic fixups and all old IRQ/reset/
MEPC functions remain unchanged. Current ABI metadata is53 public/26 hidden,
120 undefined and878 relocations. Two old callback-address HI references and
three new shared-helper JAL edges resolve to the actual defined symbols.

The first independent platform checker accidentally required five records in a
list filtering only the two callback-address HI references. The exact checker
preimage and observed diagnostics are retained. Its corrected metadata checker
separately requires those2 references and3 helper JALs. It reuses the exact same
compiled objects and changes no source, artifact, instruction or oracle. The
parent's separate initial-checker corrections are retained as parent evidence.

Seven finite host-only byte/metadata mutations were rejected: wrong JAL rd,
wrong no-frame-tail SP adjustment, changed live XOR operand, changed fresh ROM
copy load, wrong state addend, wrong LO anchor and lost alias visibility. No
original or rebuilt target was run/emulated.

The final product guard uses actual R55 destination310 members/221 model inputs,
manifest1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5,
after-product-copy/before-analysis-copy. Root verification remains historical
R54 SHA113301b4659372b336ca3bdcdf8900cca6dfbcf8ea1c7fea9b518ab9af3f57d1.
Original R54 producers retain their305/218 identity and exact prior-product
preimages. The parent destination five runs are retained independently of this
worker's producer results; no historical receipt is relabeled current.

Remaining limits:15378,13156 and13CC8 remain opaque; runtime contents and ROM
prototypes/physical ABI are unproved. A handled mask bit is removed regardless
of helper success. The133FA state write and13AF0 header/copy/scheduler prefixes
are real caller effects, not evidence of physical completion. Numeric data
origins prove address relationships only. These ET_REL objects are not a linked
firmware or BLE-flashable BIN; physical boot, memory map, OTA and hardwareV4.1.60
equivalence remain unverified. No network or hardware operation occurred.
