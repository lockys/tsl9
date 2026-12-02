# R25 independent core contracts

Scope: the original five DND core bodies and transparent helpers moved into the existing freestanding `dnd_actions.c/.h`. This is an independent static contract derivation and proposed synthetic host vectors. No network, original BIN execution/emulation, device, install, MMIO, or product-source change was used for this derivation.

## Evidence and current read-only recheck

- Fixed runtime: 76,800 bytes, SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`, RV32+C, load base `0x8000`.
- R20: `../../twentieth-round/native-core/{evidence-core.json,evidence-helpers.json,contracts.json}`. Fresh `audit.py --verify` completed with exit 0 and `pass:true`: 16 complete selected bodies, 1 caller window, 1 initializer window, 501 instruction VAs, 77 independently decoded immediate targets. Runtime, canonical listing, Python and r2 executable hashes remained unchanged.
- R21: `../../twenty-first-round/scheduler/README.md`; callback table is 15 slots starting `2000BE08`, stride 12; mode +0, callback word +4, argument word +8. This scheduler's low16 result convention is separate from core170E2's full32 result.
- R23: `../../twenty-third-round/dnd-contract-review/{review.md,final-source-review.md}` supplies prior integration hazards and unexecuted edge vectors. Fresh r2 additionally inspected 908E,8214,17176 directly.
- Read-only command family: pinned r2 with `-N -q -n -a riscv -b32 -m0x8000`, bounded `pD`/`pDj`, then `q`; no write/debug/emulation mode.

## Required API and call boundaries

`da_run_pair(machine,entry,a0,a1,out)` preserves both raw U32 register arguments; `da_run(machine,entry,a0,out)` behaves exactly as pair with `a1=0`. `DA_TRANSFER` remains sticky. On a provider HALT/TRANSFER, preserve the already committed memory and stop issuing later requests. Diagnostics must identify the actual inner instruction and memory address or native target, including nested B57E ->16F4A and170E2 ->A212 paths.

Core17048/16F4A/17024/17176 and feedback9770 do not define an intentional scalar result. Do not invent Boolean success.170E2 defines a full U32 mask result; transparent readers/8214 define their query result.908E has a known literal1 no-match result; on a match its tail-ROM scalar remains provider-defined. Return data and established control flow are distinct: an ignored scalar never makes an unestablished call successful.

Keep A212 internal. Do not request opaque native16F4A from B57E or opaque nativeA212 from170E2. Native9432 and13B5C are explicit local primitive boundaries for this freestanding unit; they are known in-BIN bodies, not unknowable ROM. ROM56,72,80,88,92,104,128 remain typed provider calls.17048's9102 specialization remains the existing scheduling backend contract with callback13B5C, flag0, delay20, opaque0.

## Loads and exact body semantics

All addresses below are hexadecimal. `GP=20004000`; `CFG_SLOT=GP+54` is a live pointer. Independent provider callbacks may mutate RAM; those mutations are synthetic test effects, not evidence of native concurrent scheduling.

| Entry | Required behavior |
|---|---|
|81AA|Unsigned byte GP+AF at81AA.|
|843A|Unsigned byte GP+16C at843A.|
|8294|Unsigned byte2000BFB1 at8298.|
|9EDC|Unsigned byte GP+B4 at9EDC.|
|AB12|Unsigned byte2000BEE0 atAB16.|
|8214|Read CFG_SLOT at8218 and cfg4 bit3 at821A **before** raw unsigned a0>2 rejection. If cfg4 bit3 clear and a0<=2, read byte GP+C1+a0 at8232; result is byte<3. Otherwise result0.|
|9770|Full U32 a0 nonzero ->9432(250), zero ->9432(2); no low8 normalization.|
|1049A|Store byte0 to2000BFB4 at1049E, then internally cancel callback1049A through908E.|
|17024|Read843A. Byte0 returns; nonzero tail ROM80(taskbyte GP+16D,1) at17040, argc2.|
|17048|Full raw a0 nonzero alone reads81AA admission; admission byte0 exits before any store/call. Raw a0=0 bypasses admission. Store low8(a0) at17056; run16F4A; if full a1 nonzero run9770(full a0); choose enabled/disabled suffix using full original a0.|
|17048 nonzero suffix|Read fresh CFG_SLOT@1706C/cfg7 low3@1706E after interval/feedback. cfg7 low3=0 returns without cancellation. Otherwise tail ROM88(fresh GP+16D,2,(cfg7&7)*960000) at17098, argc3.|
|17048 zero suffix|ROM92(task,2)@170B6; reload task, ROM92(task,1)@170C0; schedule13B5C delay20@170D0; then1049A. No event4 cancellation, cfg6 persistence, BF0C clear, or BF34 rewrite is present in this body.|
|17176|ROM72(&GP+16C,0,1)@1718A argc3 must establish its byte effects; do not invent memset for missing provider. ROM128(callback170E2)@17198 argc1. Store only low8(raw registration return) at1719A without status validation. Fresh CFG_SLOT@171A2/cfg6 bit0@171A4 set ->17048(1,0), still subject to admission.|

### 16F4A interval

1. Read843A; byte0 exits before cfg/ROM/timers.
2. First CFG_SLOT@16F5C/cfg3 low4@16F60. If it is15, call8214(1). Gate result0 permits work; result1 needs fresh cfg8 bit4@16FE0 and nonzero9EDC. Otherwise exit before ROM56.
3. Distinct second CFG_SLOT@16F6A/cfg3 low4@16F6C; replace15 with1. Capture this `n` before ROM56.
4. Always call ROM56@16F80 argc0 on an admitted path, even with jitter disabled. For n0/1 use base2000, modulus1001; n2 base3000, modulus2001; n3..14 base(n-2)*5000, modulus5001.
5. After ROM56, load fresh CFG_SLOT@16F94/cfg4 bit0@16F96. Duration is base plus unsigned q%modulus only if this bit is set. Unknown q is tolerable if fresh jitter bit clear; unknown flow is not. `FFFFFFFF` is a legitimate known q, not an unknown sentinel.
6. ROM88(taskbyte@16FAC,1,floor(duration*1000/625))@16FBC, then reread taskbyte@16FC8 and ROM88(task,4,80)@16FD4. Max duration65000/ticks104000; bounded multiplication cannot overflow U32.

### 170E2 task handler

Incoming a0 does not select work; retain full a1. Process only one branch in bit priority1,2,4. If no selected bit, return literal0 even if other bits are set.

- Bit1:16F4A; then **one** pointer load CFG_SLOT@170FA, cfg8 low4@170FE, cfg3 low4@17102 from that same captured pointer. If cfg3 low4=15, read8294; cap value at3 only when mode is exactly1. Run internalA212(value); return original a1 XOR1 after its established return. It still reaches A212 if16F4A exits because enable byte0.
- Bit2: read fresh cfg4 bit4@17146. If clear, disable(0,1) without readingAB12. If set, readAB12; nonzero skips disable. Either established route returns original a1 XOR2.
- Bit4: native13B5C(0)@1716C, argc1; then original a1 XOR4 after established return.

### Exact 908E cancellation

Scan callback words for the first equality, up to15 slots. It can match callback0 in the first free slot; do not silently require a nonzero callback. Stop scanning after first match, even if later identical callbacks exist.

On match: read opaque word@90B2; if nonzero, ROM104(opaque)@90BC argc1; then read **fresh** GP+AE taskbyte@90D0; then store callback word0@90DC; store opaque word0@90E0; tail ROM92(task,(1<<index)&FFFF)@90EC argc2. Keep mode byte unchanged. A task-read failure occurs before either word clear; a ROM92 failure occurs after both word clears. ROM104 may mutate task or slot content: use original selected slot index, fresh task, then the two forced clears. No match returns known1 without reading task or invoking ROM.

## Falsifiable standalone host vectors

Provider allowlists should fail on unexpected native/ROM targets rather than return successful noops. All failure vectors assert no later requests, exact diagnostic site, and committed prefix.

| ID | Synthetic setup | Required observation |
|---|---|---|
|RAW100|17048(100,0),admission1,cfg7=1|enable0; no ROM56;88(task,2,960000).|
|RAWFF|17048(FFFFFFFF,0),admission1,n1,jitter0,cfg7=0|enableFF;56 then88(event1,3200),88(event4,80).|
|FEEDBACK100|17048(100,100),admission1,cfg7=0|enable0;9432(250), proving both fullword tests.|
|DENIED|17048(1,FFFFFFFF),admission0|No write,feedback,ROM,schedule.|
|DISABLE|17048(0,0),admission unknown|No admission read;92(event2),fresh92(event1),schedule13B5C/20,clearBFB4,cancel1049A.|
|DFAIL|First disable92 returnsHALT/TRANSFER|enable0 committed; no second92/schedule/BFB4 clear.|
|INTERVAL0|enable0,CFG_SLOT unknown|Returns without CFG_SLOT read,ROM56 or timers.|
|JITTERFF|n1,jitter1,qFFFFFFFF|q%1001=619;duration2619;event1ticks4190,event4ticks80.|
|BOUNDS|n0/1 q1000;n2 q2000;n3 q5000;n14 q5000,jitter1|ticks4800,8000,16000,104000 respectively.|
|MISSING56|jitter0,no ROM56 provider|HALT at16F80 before timers.|
|UNKNOWNQ|ROM56 returned unknown q,fresh jitter0/1|jitter0 ->event1base; jitter1 ->HALT before event1.|
|LIVECFG|ROM56 changes CFG_SLOT to configB;cfgA n1/jitter0,cfgB n14/jitter1,q1000|Captured n1 retained; fresh jitter1 gives4800, not104000.|
|LIVETASK|First interval88 changes task7->9|event1 uses7,event4 uses9.|
|LIVE92|First disable92 changes task7->9|event2 cancellation uses7,event1 cancellation uses9.|
|SPECIAL15|n15,cfg4bit3clear,channel1=2,cfg8bit4clear|8214 returns1,interval exits before56; channel1=3 instead permits n15->1.|
|EVENTS|mask8,9,10000001,10000002,7|return0,8,10000000,10000000,6 with exact single selected branch.|
|INTERNALACTION|bit1,enable0,cfg3=0,cfg8=9,mode2|InternalA212 setsBFB4 then schedules1049A9000; no opaqueA212 call.|
|CLAMP|bit1,enable0,cfg3=15,cfg8=9,mode1 vs2|A212 receives3 vs9; exact equality and same-pointer cfg loads.|
|BIT2GUARD|bit2,cfg4bit4clear,AB12 unknown|NoAB12 read; disable path progresses. Bit4set/AB12=2 skipsdisable,returns maskXOR2.|
|ROM128FF|ROM72 establishes byte0,ROM128=FFFFFFFF knownFULL,cfg6=0|taskFF; no status rejection.|
|ROM128LOW8|ROM128 value123456AB knownFF vs7F|knownFF storesAB;known7F HALTs before taskstore.|
|ROM72ABSENT|17176 with missing72|HALT at1718A; no registration/taskstore.|
|INITLIVE|ROM128 changesCFG_SLOT to configB,configB cfg6bit0=1,admission0|ROM72/taskbyte stores remain;fresh cfg6 attempts enable gate;no timer.|
|CANCELTASKUNKNOWN|1049A with matching callback,opaque0,GP174 unknown|BFB4=0;HALT90D0/address200040AE;both slotwords intact.|
|CANCELFREE|Matching slot6,opaque nonzero;104 changes task7->9|104 then fresh task9;both words clear;92(9,40);mode byte retained.|
|CANCELTRANSFER|104 returnsTRANSFER|Both slotwords intact,task unread;no92;subsequent da_run_pair remainsTRANSFER.|
|CANCEL92FAIL|92 returnsHALT after matching slot|Both words already0;mode retained;no later calls.|
|FIRSTMATCH|Slots0 and14 match1049A|Only slot0 cleared/cancelled;slot14 unchanged.|
|NOMATCH|15 nonmatching known callback words,task unknown|Returns known1;task unread,no ROM calls.|
|B57ENESTED|B57E valid raw,enable1,ROM56 missing|HALT identifies16F80;no opaque16F4A call,priority/reset/pending suffix absent.|
|PAIRCOMPAT|Fresh equivalent machines:da_run(entry,x) vsda_run_pair(entry,x,0)|Identical memory,requests,scalar,flow,diagnostics.|

These numerical expectations derive from saved and freshly rechecked instructions. Passing reconstructed host checks proves selected contracts only; it does not prove original-ROM equivalence, board viability, actual timer units, linked firmware, physical I/O, or OTA acceptance.
