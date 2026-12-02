# Original NV write caller contract

[繁體中文](readme.zh-TW.md) · [English](readme.en.md)

This offline static review follows original callers after config+60→197BE returns. Across the retained branches in both candidate residents, the known new write/timer A1..A5 output differences are overwritten before any read. They are gone before the next unreviewed call, App `19AF8→19106`. This is a conditional register projection, not a proof of whole memory, full ABI, caller replacement, installed ROM or hardware compatibility.

The checker performs raw operand decoding, CFG traversal and finite may-def/use set propagation. It never executes CPU/ISA/ESIL, native/HOST code, MMIO or hardware, uses the network, fills sparse HEX holes, generates opcodes/images/BINs, or reruns old matrices.

## Actual source ranges

Original ID2966 V4.1.60 SHA-256: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, file size76800. Analysis VA base8000 and offset=VA−8000 establish no physical hardware mapping.

|Source|Bytes|Rows|
|---|---:|---:|
|App199E2..19B16|308|106|
|Write/timer/four Flash leaves|294|115|
|Original FW subtotal|602|221|
|Each candidate table_init|160|61|
|Each candidate post_init|272|87|
|Each candidate free|212|73|
|Each candidate initializer|228|92|
|Two candidate subtotal|1744|626|
|Total|2346|847|

`ledger.json` retains every raw byte, PC and decoded operand, plus candidate view→original HEX source mappings, extents and hashes. Actual mode rereads and verifies both complete candidate HEX identities through the existing strict sparse reader; the eight retained ranges contain no filled holes. These candidates are not proved installed ROM. Existing sealed decoders and standard/conditional Xwchc encoding references remain unchanged.

## Callsites and every retained branch

|Candidate|config+60 load|Actual JALR|Return JAL|Loop header|
|---|---|---|---|---|
|carrier|44144 `585c`|44152 `0297`|44154 `f9b7`|44122|
|carrier-dec2023|440B0 `585c`|440BE `0297`|440C0 `f9b7`|4408E|

The load is LW A4,60(S0); the call is JALR RA,A4,0. Return jumps to the loop header. A0=u32(fresh config+8 + fresh u16(config+12) × preincrement S2), A1=block>>2, A2=fresh [S1+32] temporary source pointer. Immediately before calling, SW A0,0(A2) writes the destination into the buffer and S2 has been incremented. Original write ignores entry A1.

Only under unchanged App fields/defaults are block256, count3, A1=64 and destinations08077C00/08077D00/08077E00 supported. These conditional numbers establish no Flash ownership. Def/use does not use count3 or block256 to prune branches.

The loop header overwrites A5 then A2. The next-write branch defines A1/A0/A4 before reading them. A3 retained from a previous callback is also defined before use by actual original next-write leaves. The free branch includes null, out-of-range, scan, merge and early returns; free is not treated as a generic ABI-preserving black box. Its incoming A1/A3/A4 are not read before definition, although early returns can let their values survive local returns.

Table return enters post_init+C8: carrier43C92, historical43C06. A5 is immediately loaded, followed by a global load defining A3, a LUI defining A2 and a shift defining A4, all before use. Post_init returns through initializer+D0 to App19AEE. A1 may survive those three returns, but App19AF2 `8545` explicitly sets A1=1;19AF4 sets A0=64 before19AF8 calls19106.

`def-use.json` has three profiles per candidate: bound A1..A5 differences, unbound config+60, and all A/T registers. Both bound profiles visit252 static nodes with zero read-before-write and no remaining A1..A5 at19AF8. The unbound profile can retain A3 at the next+60 call and keeps that indirect frontier unresolved. Every actual branch contributes both edges. Unknown callees are never summarized as preserving registers.

The all-A/T profile still permits A7 and T0..T6 to escape to the next unreviewed call. This is no permission to clobber arbitrary caller-saved registers. It only compares the five actual differences documented in the pinned native review, without replacing source evidence with PSABI assumptions.

## Frame and source preservation differences

Original write reserves32 bytes, saves A2 at callback entrySP−20 and freshly reloads it at197D2. New write reserves16 bytes and holds source in S0, additionally saving incoming S1 at entrySP−12. Both save RA at entrySP−4 and incoming S0 at entrySP−8.

Before the original source reload, reviewed leaves write only the MMIO words40022004/40022024/40022010/40022014. The fresh saved source equals the retained source only if that saved word is disjoint from those words, other saved words and external writes. Later256-byte destination writes must also avoid saved frame words required for restoration.

All retained resident callers' explicit SP accesses stay within their current frames and do not read the callback entrySP−20 source slot. Arbitrary pointer aliases or later unknown functions could still observe differing private-frame residue. Thus the result excludes adverse config/heap/source/destination/frame/MMIO aliases, intervening writes and observers of private-frame residue. Both frames must be valid, live GP and fresh observations must match, and all original/native polls must return normally.

## config+60 is not a literal pointer table in the file

|VA|File offset|Original bytes|Actual effect|
|---|---|---|---|
|19A80|11A80|`17070000`|AUIPC A4,0|
|19A84|11A84|`1307e7d3`|ADDI A4,A4,−706|
|19A88|11A88|`bac6`|SW A4,76(SP)|

Record base is App SP+16, so SP+76 means record+60. The computed value is19A80−706=197BE. Only the runtime word has little-endian representation `be970100`; no original file offset is established as a replaceable four-byte literal pointer. The complete pair+store is19A80..19A8A,10 bytes. Previous19A7E/file11A7E `bac4` stores+56; next19A8A/file11A8A `1167` is LUI A4,4000. All are retained in the complete App308-byte evidence. This supports later real assembler relocation/placement planning only; no image was changed.

Within reviewed sources, the direct timer19764 call is197E2 with A0=1. All possible firmware callers were not enumerated; this local result does not cover unknown timer callers.

## Replay and precise unresolved edges

```sh
python3 -B check.py --project-root ROOT
python3 -B check.py --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin
python3 -B check.py --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin --candidate-root /absolute/analysis/wch-resident-candidate-2026-10-21
./check.sh --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin --candidate-root /absolute/analysis/wch-resident-candidate-2026-10-21
```

Use the installed Python directly on Windows. Default checks sealed metadata and reports zero actual source counts. FW input rereads602 bytes/221 rows; candidate-root additionally rereads two HEX sources'1744 bytes/626 rows. Candidate-root requires FW and may reference the existing D directory without copying it. Source lookup supports W/D/P layouts.

Nine controls flip an actual raw bit while requiring only the chosen decoded field to change: pointer ADDI immediate, App A1 destination, write source-save offset, computed call register, loop jump target, buffer-load offset, post_init A3 destination, free A3 destination and initializer result source. The real source gate rejects all. Two counterfactual def/use controls additionally show that removing App19AF2's A1 kill exposes an A1 escape, while removing43C94's A3 kill exposes A3 reads at43CA0/43CB6/43CCC. Modified instructions are neither executed nor exported.

The first bound-profile unreviewed edge is19AF8 `eff0efe0` →19106, link return19AFC. A broader memory/caller replacement proof needs actual evidence for that callee and observers of differing private-frame residue. Without config+60 binding/preservation conditions, the frontier is earlier at computed44152/440BE. No unknown call is silently treated as safe.

Old seals and implementations remain unchanged. Full ABI, fault/IRQ/asynchronous equivalence, whole OTA, installed ROM, guaranteed poll termination, hardware compatibility and new hardware features remain unproved.
