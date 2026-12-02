# R24 independent C-port contracts

Offline static review, 2026-10-18. Runtime is 76,800 bytes at base `0x8000`, SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`. No original BIN execution/emulation, network, installation, BLE/CAN/Flash or hardware operation occurred. These are reconstruction contracts, not recovered original C or physical behavior.

`audit.py` freshly decoded **17 complete intervals / 497 instructions**, matching every instruction's bytes, size and opcode against both frozen evidence and canonical listing. Every selected conditional target lies inside its interval. Input/tool hashes were identical before/after; all r2 stderr was empty. Run: `python -X utf8 -B audit.py`. It emits the source hashes, span hashes and direct edges without changing files. No current R23 production file was edited.

## Evidence and boundaries

All ends below are exclusive. Source P is [R21 producer native evidence](../../twenty-first-round/producers/native-evidence.json); H is [R20 helper evidence](../../twentieth-round/native-core/evidence-helpers.json); C is [R20 core evidence](../../twentieth-round/native-core/evidence-core.json); O is [R21 observer helper evidence](../../twenty-first-round/consumers/evidence-observer_helpers.json). Readable counterparts are the frozen `DISASSEMBLY.asm.txt` in the same round directories.

| Entry interval | Source | Immediate edges or operation |
|---|---|---|
| `A212..A2A0` | P | `A21C->8294`, `A226->81DE`, `A234->A128`, `A23C->8214(2)`, tail `A284->9102`, tail `A292->10692` |
| `A128..A20E` | P | `A136->AB12`, tail `A148->CEBA(3,1,0)`, indirect `A1C2` through word `40038`, tail `A1F2->B574` |
| `B574..B57E` | P | `B578` writes BF0C; no callees |
| `B57E..B5BA` | P | `B594->16F4A`, conditional `B5A4->9EE2`, then `B5AC` writes BF0C |
| `1049A..104AE` | P/H | clear BFB4 at `1049E`, tail `104AA->908E(1049A)` |
| `81DE..81EE`, `8294..829E`, `AB12..AB1C`, `9E8E..9E94` | P/H | selector, mode, observation and clear-gp183 leaves |
| `8214..823E` | H | cfg4 bit3 plus unsigned channel/counter gate |
| `CEBA..CEDA`, `10692..106B8` | P | direct BF34 record / non-mode1 duration producer |
| `9EE2..9F26` | O | clear gp180, conditionally schedule `9E94` |
| `9E94..9ECC` | O | cfg8/observation gate, then gp354 **low bit inversion** to gp180 |
| `16F4A..17024`, `908E..9102`, `9102..922E` | C/H | existing R23 interval implementation / cancel / scheduler boundaries |

`A20E..A212` is the adjacent `A128(1)` wrapper, not part of A128. `B5BA` begins the original-frame observer, not part of B57E. `104AE` begins the mode6 template callback, not part of 1049A. The supplied runtime's backed range is `8000..1AC00`; ROM pointer words `40000+offset` are outside it.

## Exact core contracts

Use `uint32_t raw` for entry a0; branch tests use the complete word. `SB` alone truncates to low8. `GP=0x20004000`; config pointer is the live little-endian word at `GP+84`; every separately executed pointer load is significant. State bytes gp180/182/183/184/186/187/188 are `200040B4/B6/B7/B8/BA/BB/BC`. Pending request BF0C is `0x2000BF0C`; mode BFB1 and pending BFB4 are distinct absolute bytes.

**A212:** read BFB1 through8294. If mode is not exactly1, tail10692 with original raw. For mode1 compute `selector=(cfg5&3)+1` once through81DE and retain that value across all downstream provider mutations. If selector bit0 is set, call A128(raw). If that call establishes RETURNED, selector bit1 then controls the second branch. With bit1 set, call8214(2) **before** testing original raw for zero. Continue only if that gate is nonzero, raw is nonzero, and a fresh pointer/cfg3 load has `(cfg3&15)!=15`. Compute low32(raw*1000), read gp184, write `(old+1)&3` to gp184 atA268, write1 to gp183 atA272, then tail9102 `(callback=9E8E,mode=0,delay=low32 product,opaque=0)`. No standalone enable read, bool normalization, implicit mode support check or selector reload exists.

**A128:** first read gp180. If it is nonzero, raw0 returns immediately without reading AB12 or gp187. Raw nonzero then reads AB12 (byte BEE0); only nonzero observation tails CEBA(3,1,0). This priority path does not enter the countdown logic.

With gp180=0, load gp187. Raw nonzero and old gp187 nonzero returns without config reads/stores. Otherwise raw nonzero first stores low8(raw) to gp187 atA154, then loads the config pointer once atA15C. Let `k=cfg4>>6`: k=0 sets gp188=0; k=1 sets1; k=2 reads old gp188 and sets `(old==0)`; k=3 sets3. The same retained pointer supplies cfg9. Let `j=cfg9&3`: j=0 sets gp186=0; j=1 sets1; j=2 preserves it; j=3 calls ROM+56 with no arguments and stores **return bit0 only** atA1C6. Next selection reads gp188/gp182/gp186 after that provider returns.

Raw0 with old gp187=0 returns. Otherwise store `(old-1)&255` atA1D4. If the new byte is nonzero, return. At zero, read gp186 and store `(old==0)` atA1E2, then select the pending request. There is no config read in this countdown branch.

Selection loads gp188 atA192. Zero reads gp182 and suppresses the request if nonzero; otherwise gp186 zero/nonzero selects1/3. gp188 exactly3 selects12/10; every other nonzero byte selects9/11. These tests are on unsigned **bytes**, not normalized bit0: old gp186=2 is nonzero, old gp188=255 is neither0 nor3. Tail B574 writes the selected request byte. No CAN send occurs in A128.

**B574:** store low8(raw) toBF0C atB578 and return. **B57E:** proceed only when `((raw-1u)&255u)<=17u`; otherwise no helpers or writes. Preserve original raw across `16F4A`. If its flow RETURNED, call9EE2 only when unsigned `raw<=11u || raw==18u`. Only after all selected calls RETURNED, write low8(raw) toBF0C atB5AC. This is not interchangeable with B574.

**1049A:** clear BFB4 first, then tail the existing908E cancellation body with callback1049A. Provider HALT later in908E leaves the clear committed. It does not clear BF0C/gp187/BF34 itself.

Ordinary bodies above do not promise a semantic success scalar. If following the R23 API policy, leave unused result masks unknown; do not invent a success1. A provider may establish RETURNED while its discarded scalar is wholly unknown. HALT or TRANSFER flow must propagate without later stores/calls.

## Transparent leaves versus unresolved in-BIN bodies

8294 reads unsigned BFB1; AB12 reads unsigned BEE0. 81DE uses only cfg5 low2. 8214 reads cfg4 bit3 first and returns0 if set; otherwise unsigned channel>2 returns0; otherwise returns `(gp[193+channel]<3)`. Thus8214(2) reads gp195, never a cached mode. 9E8E only clears gp183 at9E8E.

If not ported in this slice, **10692, CEBA and9EE2 are missing original in-BIN bodies**, not external ROM services. Each reached edge needs an explicit declared provider with its native target/callsite/arguments, or HALT at that frontier. Their source bodies are nevertheless known:

- 10692 substitutes1 only for raw0, stores BFB4=1, then tails9102 `(1049A,0,low32(selected*1000),0)`.
- CEBA writes BF34=1, BF35=low8(a0), BF36=low8(0u-a2), BF37=low8(a1), in that order.
- 9EE2 clears gp180 **before** config reads; cfg8 bit4, AB12 nonzero and gp354=0 jointly select tail9102 `(9E94,0,10000,0)`.

**9E94 callback:** read live pointer/cfg8 bit4. Clear bit selects gp180=0 without reading AB12/gp354. Set bit reads AB12; zero selects gp180=0 without gp354. Nonzero observation reads gp354 and stores `(gp354 ^ 1)&1` to gp180 at9EC4. This is inversion of bit0, **not** a full-byte zero test: gp354=2 yields1, gp354=255 yields0. Only bit0 of gp354 is consumed here, unlike9EE2's complete-byte zero predicate.9EE2 schedules this callback; it does not execute it synchronously. Missing schedule flow must not be replaced with execution of9E94.

B57E must finish16F4A before entering9EE2.9EE2's cfg8 pointer/byte and AB12/gp354 observations are therefore made after any provider mutations during16F4A.9EE2 clears gp180 before these reads. Only after its optional9102 schedule establishes RETURNED may B57E commit BF0C. A schedule HALT/TRANSFER preserves gp180=0 and any interval/provider prefix, but leaves BF0C unwritten by B57E.

16F4A/908E/9102 have known local bodies; external ROM contracts remain downstream of them. A212 is no longer an unported frontier only after its actual body and every reached edge are routed. Update `ram_bridge` recognition/routing and existing general-BLE B57E caller14742 consistently; direct entry tests alone do not establish bridge reachability.

## Synthetic test vectors and domains

Assume otherwise-known RAM, valid cfg pointer, gp180/gp182/gp187=0, and successful declared provider flows unless specified. These are test specifications derived from instructions, not original execution results.

| Vector/domain | Required observation |
|---|---|
| A212 mode byte0..255 | mode1 selects local path; all other bytes tail10692(original raw) |
| mode1 cfg5 low2=0/1/2/3 | selector1/2/3/4; respectively A128 only / gate path only / both in order / neither |
| selector2, raw0, cfg5 known but cfg4 bit3 unknown | still reaches8214's cfg4 load at821A; cannot early-return on raw0 before the gate |
| gate cfg4 bit3=1, gp195 unknown | gate0 with no gp195 read; bit3=0 uses unsigned gp195 values0/1/2=>1,3/255=>0 |
| selector2, gate1, raw1, cfg3 low4=15 | no gp184/gp183 write or schedule; test other cfg3 bits unknown with known low4 |
| selector2, gate1, raw1, cfg3 low4=14, gp184=255 | gp184=0 then gp183=1 then9102(9E8E,0,1000,0) |
| A128 priority=1, raw0, gp187=2 | gp187 remains2; no AB12 read, config read or pending request |
| priority=1, raw0x100, BEE0=1 | CEBA(3,1,0); no count initialization; missing CEBA HALTs atA148 |
| priority=0, raw0x100, old count0, cfg4=0,cfg9=0 | count stores0 but still selects request1; raw0 with old count0 performs no request |
| raw1/count1 and raw0/count2 | first returns unchanged; second commits count1 then returns |
| raw0/count1, gp186=0/1/2/255 | count0, gp186 becomes1/0/0/0; gp188=0 then requests3/1/1/1 |
| cfg4 top2=0/1/2/3 with old gp188=0/2 | new gp188=0/1/(1 or0)/3; cfg4 unrelated low6 may be unknown |
| cfg9 low2=0/1/2/3 with old gp186=2 | gp186=0/1/2/(ROM56&1); no ROM call in first three cases |
| cfg9=3, ROM56 RETURNED known mask1, value0/1 | enough information to store gp186=0/1; unknown high31 bits must not cause HALT |
| cfg9=3, ROM56 RETURNED known0 | HALT on consumed bit atA1C4; count/gp188 prefix remains; no invented gp186 or BF0C write |
| cfg9=3, ROM56 HALT/TRANSFER | exact flow propagates atA1C2; no later gp186/BF0C store |
| ROM56 mutates gp188/gp182/gp186/gp187 | selection reads fresh gp188/gp182; A1C6 overwrites gp186 with q&1; provider-mutated gp187 remains |
| ROM56 during A128 mutates GP+84/cfg5/BFB1 | A212 retains initial mode/selector, then8214 and cfg3 read fresh pointer; no redispatch or selector reload |
| selection gp188=0/3/1/2/255, gp186=0/2 | requests1/12/9/9/9 or3/10/11/11/11; gp182 suppresses only gp188=0 |
| A128 config pointer invalid/unknown after admission | raw's byte store atA154 remains committed; no guessed config result |
| B574 raw0/18/19/0x100/0x101/FFFFFFFF | BF0C=0/18/19/0/1/255 with no helper calls |
| B57E raw0,19,255,0x100,FFFFFFFF | reject without helper call or pending write |
| B57E raw1,11,12,17,18 | all call16F4A; 1/11/18 also9EE2; final byte commits only after selected calls return |
| B57E raw0x101,0x10B,0x112,0xFFFFFF01 | admitted by low byte; skip9EE2 because full unsigned value exceeds11 and is not18 |
| B57E exhaustive low8=0..255 with upper=0,100,80000000,FFFFFF00 | admit exactly low8 in1..18;9EE2 only full raw1..11 or18 |
| B57E helper HALT/TRANSFER after mutating SRAM | preserve provider prefix; no BF0C overwrite and no later helper |
| B57E raw1,16F4A provider changes GP+84/cfg8/BEE0/gp354 |9EE2 uses fresh values after the provider, clears gp180, optionally schedules9E94, then BF0C=1 |
|9EE2 cfg8 bit4=0/1, BEE0=0/1, gp354=0/1/2/255 | clear gp180 always; schedule only bit4=1,observation!=0,gp354 exactly0; callback/mode/delay/opaque9E94/0/10000/0 |
|9EE2 schedule HALT/TRANSFER inside B57E | gp180 clear remains; BF0C sentinel survives; no synchronous9E94 execution |
|9E94 cfg8 bit4 clear with unknown BEE0/gp354 | gp180=0 without irrelevant reads |
|9E94 bit4 set, BEE0=0, gp354 unknown | gp180=0; no gp354 read |
|9E94 bit4 set, BEE0=1, gp354=0/1/2/3/254/255 | gp180=1/0/1/0/1/0; known mask1 for gp354 suffices |
| delay raw1/0x100/FFFFFFFF/80000000/10000000 | low32 products1000/256000/FFFFFC18/0/80000000; no signed overflow UB or zero-to1 rewrite in A212 |
| 1049A, cancellation provider HALT | BFB4=0 committed; BF0C/gp187/BF34 unchanged by1049A itself |

Known-mask consumption: full32 for dereferenced config pointers; cfg5=03, cfg4=A128 C0 or8214 08, cfg9=03, cfg3=0F, cfg8=10, gp184 input=03 (only `(old+1)&3` is consumed), ROM56=01,9E94's gp354=01.9EE2's gp354 zero predicate consumes the full byte. State counters/zero predicates must not silently treat unknown bits as zero. A conservative unresolved predicate may HALT; any chosen continuation must be established by known bits. Unknown unconsumed fields must not create a false failure.

No contradiction was found in the frozen R20/R21 producer prose for these bodies. Its raw-word/byte warnings agree with fresh decoding. The R23 phrase “A212 is still unported” remains true for the reviewed baseline; change that status only with concrete routing and tests. This review does not grade unimplemented transport consumers or claim full feature closure.
