# ID2966 residual data contracts

The useful new minimum is a **conditional two-byte source carrier at `[1AB44,1AB46)`**. No native provider is generated here and all31 current canonical contracts remain unresolved. The seven requested gaps total471B; their adjacency, string appearance and zero/FF contents are not used to infer object boundaries.

## Confirmed original source and conditional local reader

The fixed ID2966 V4.1.60 image SHA-256 is `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Current full-stage receipt SHA-256 is `8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852`. Both actual638-section C/C++ numeric witnesses reproduce every allocated non-RAM source byte; the actual8083 semantic relocation records and relevant materializations are parsed independently.

Reset186AA/186AE computes GP20004000.186BA/186BE computes initializer1AB60;186C2/186C6 establishes destination `[GP,GP+128)`.186CE LW and186D2 SW, incrementing by4, implement its128B copy. The original initializer fields at offsets12/28/36 contain1AB38/1AB42/1AB44 respectively. This is an original instruction/source relationship, not observed physical startup.

The represented GATT path at88CA copies GP into a4;88CE is `C.LW a4,36(a4)` (raw5853), then88D0 is `LHU a4,0(a4)` (raw03570700). Therefore **if GP+36 still holds its initialized pointer and this represented path executes with valid reads**, it consumes exactly1AB44 and1AB45. The original little-endian value isFFF1. This does not establish a whole C object, permanent pointer identity, resident callback ABI or physical GATT behavior. Current captured direct control/RELA references introduce no known entry at88CE/88D0 bypassing the load; arbitrary indirect entry and memory/IRQ aliases remain open.

This source is presently unallocated: file offset76612, size2, SHA-256 `38999152af10c421ddd26ea0baa3ad39ac02d45108d0bd2a6689321273293632`. A later implementation may add just this source carrier/backend fixture, preserving all31 canonicals. The initialized raw pointer requires original-VA placement or an explicitly proved true relocation contract; it must not silently acquire arbitrary-relocation safety.

The other two initializer values are less complete evidence. GP+12=1AB38 and GP+28=1AB42 are attribute value pointers passed through8FCC to nominal slot40130. Candidate header layout is already recorded in the sealed GATT resident review, but no original resident byte reader proves their extent. No2B service-value or1B property object is admitted merely from that candidate layout.

## Source/read-domain ledger

| Unallocated source gap | Original consumer evidence | Remaining condition |
|---|---|---|
|1A088..1A0DC,84B|CF5A LBU through1A078; full local offsets0..4095. D2CC/D2D4 also passes1A0D8 with a2=3 to nominal4004C.|Full lookup needs end1B078,1144B beyond retained image. The opaque call's numeric3 is not a proved read extent.|
|1A430..1A4E4,180B|Setters EFAC/EFEE/EFF8 store source pointer; observed limits17/17/53. EE54 compares sampled U16 counter/limit;EE86 reads U16.|With a coherent unchanged selected pointer/limit, conditional spans are34/34/106B (174B), leaving three2B gaps. Global lifetime/IRQ/alias closure is unproved; F0C4 passes the state address to unknown40048. No180B or174B object is declared.|
|1A606..1A680,122B|Eight source-bound pointer arguments at11EEC,11FE0,12036,120B2,1211C,12130,12372,1237A; exact call sites/arguments are retained in JSON.|No original local source read width.1A638's fresh U8-derived pointer can reach1AC32 on its first iteration, and conditionally1AC56 over iterations0..3; numeric a2=6 does not prove a6B read or actual bad access.|
|1A69C..1A6A4,8B|131AA/131AE materializes1A69C;131B4 passes it with a2=4 to nominal4004C.|Resident implementation/ABI/read extent remains unknown. Neither4B nor8B is supplied.|
|1AAE8..1AB04,28B|17832 fresh U8, scaled by4 before17844 LW.|Full first-sample domain requires1024B,744B missing. This28B prefix corresponds only to hypothetical first index0..6; laterREM7 is not a first-read guard.|
|1AB1C..1AB34,24B|199FC/19A00 materializes1AB1C;19A04 calls nominal4003C with a2=21.|Numeric21 is an opaque parameter, not a proved21B source read or NUL/string extent.|
|1AB37..1AB50,25B|Conditional local LHU at1AB44..46; initializer value pointers1AB38/42; A146 fresh U8→A158 LHU through1AB48.|Only the2B conditional reader is newly narrow.1AB48's full512B domain lacks328B; initial pointer aliases and resident reads remain open.|

`read-domain-ledger.json` contains original VA/file-offset/hash maps, current materializations, exact original PCs, conditional source spans, actual C/C++ artifact hashes and prior source-bound proof hashes. The older local proofs are reused at their original scope; they are not asserted to be a new whole-current-image guard. Callback records19DE0..19E08 are assigned to the sibling worker and are not duplicated here.

## Recompute and limits

```powershell
python -B apk-analysis/tsl9-v4160-residual-image-2026-10-21/data-contracts/inspect.py --check
```

This re-parses actual local ELF metadata/source bytes and verifies the retained bounded disassembly snapshot; it does not invoke radare2, a producer, compiler, target, emulator or network. The snapshot was produced using the existing local radare2 static disassembler only. An initial diagnostic print used the wrong JSON address key; a later checker literal typo for5853 was replaced by direct compressed-instruction field decoding before the first accepted ledger. Neither was an original-artifact failure.

No ROOT/D/source/model/old seal change, canonical binding, firmware output or hardware operation was performed. A source-carrier proposal is neither complete firmware reconstruction nor OTA readiness.
