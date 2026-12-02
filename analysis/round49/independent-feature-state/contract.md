# R49 independent feature-state clear wrappers

## Source and boundary

Evidence is fixed server Runtime V4.1.00, base 0x8000, SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc; canonical SHA256 82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. This does not establish the screenshot V4.1.60 or hardware compatibility. static-evidence.json independently retains fresh radare2 pDj exact-byte-range output identities, raw bounded bytes, canonical comparisons, 15 PC pairs and original product guards.

The deep scope is exactly the 15 half-open ranges below: 116 instructions, 356 bytes. Each ends at the stated JR, without consuming a following RET or adjacent feature function. C516 is 18 instructions/46 bytes; the other 14 total 98 instructions/310 bytes. The remaining 12 new functions, orchestrator, GP wrappers and AF18 registration are peer-only semantic scope. No named vehicle feature is inferred from a RAM address.

| Function range | Referenced destination a0 | Raw a2 | Final JR |
|---|---|---:|---|
|A936..A94C|2000BED0|13|A94A|
|AED6..AEEC|2000BEE0|10|AEEA|
|B46A..B480|2000BEEC|16|B47E|
|C25A..C270|2000BEFC|28|C26E|
|C516..C544|first 2000BF18; then live gp+208|12;8|C542|
|CD08..CD1E|2000BF24|16|CD1C|
|CF4C..CF62|2000BF34|16|CF60|
|D0CC..D0E2|2000BF44|19|D0E0|
|D39C..D3B2|2000BF58|12|D3B0|
|DF2E..DF44|2000BF64|28|DF42|
|EF6A..EF80|2000BF80|12|EF7E|
|F6FE..F714|2000BF8C|24|F712|
|1000A..10020|2000BFA4|12|1001E|
|10A9A..10AB0|2000BFB0|20|10AAE|
|1836C..18384|2000C91C|52|18382|

## Single tail-provider wrappers

Fourteen functions perform LUI a5,0x40; fresh 32-bit LW t1,72(a5); a2=the raw operand above; a1=0; AUIPC/ADDI a0=referenced RAM; JR t1. The 52 operand at 18374 uses a 4-byte LI; smaller LI encodings remain literal too. JR t1 uses rd0 and preserves the original caller's RA for the provider's eventual return. There is no separate stack frame, no guard, no status test, no post-provider store and no explicit normalized return. The final a0 comes from the opaque provider if it returns normally.

These operand shapes are consistent with a clear/memset-like service. They prove requested operands only. The table entry's physical ROM binding, length unit, actual memory effects, valid spans, provider return, and a successful clear are unconfirmed. New symbols must remain undefined layout dependencies, without invented allocation or host ROM implementation.

## C516 exact two-stage order

C516 ADDI sp,-16; C518 SW old s0,8(sp); C51A LUI s0,0x40; C51E fresh LW a5,72(s0); C520 SW RA,12(sp); C522/C524 set a2=12,a1=0; C526/C52A construct BF18; C52E JALR a5 (rd1).

After that call returns, C530 freshly loads t1,72(s0) again. It then C534 reloads saved s0 and C536 reloads saved RA. Only then it sets a2=8,a1=0,a0=live gp+208, restores SP at C540 and tails with JR t1 at C542. This is a second independent provider read, not reuse of a5. s0 is used as the table base across the first opaque call; callee preservation is an external ABI obligation rather than a proved physical provider property. Saved stack values and gp are read at their actual sites; there is no synthetic snapshot or rollback.

The first clear-shaped operation can affect state before the second provider is even read. If the first operation does not return, neither the second read nor epilogue executes. No success/failure recovery or combined-transaction behavior exists here. There is no instruction-level post-call assertion that BF18 or gp+208 contains zero.

## Symbolic address contracts

All 15 pairs are genuine R_RISCV_PCREL_HI20 (23) + R_RISCV_PCREL_LO12_I (24), high and low using a0, low anchored to its own AUIPC. Fourteen target new data symbols with addend zero. The pair at 10AA6/10AAA computes 2000BFB0; with existing __tsl9_state_bfb4 it requires high addend -4 and low addend zero to the actual AUIPC anchor. This is only an address relation. It does not establish a struct base, layout size, disjointness or initialization result.

The deep scope contains no direct JAL relocation. Native checking may normalize only these 120 relocation bytes while preserving the remaining 236 bytes literally, including ROM reads, gp displacement, save/restore order, raw operands and JR encodings. A unit count of 27 functions/746 bytes and 59 relocations is cohort metadata, not a claim that all those functions were independently semantically reviewed here.

C634's existing 18-byte body is a shared hidden-alias contract handled as a preservation proof, not a new body in this scope. AEEC is a callback-address reference only; its body is excluded. Original 925A caller closure to 1524E is integration evidence, distinct from these wrappers' deep logic.

## Limits

No original or rebuilt target execution, emulation, network, hardware, BLE, CAN, UART, SPI or Flash operation. No identity-chain or excluded callback bodies are inspected. Protected 1A334 content and standalone content digest are not read or produced. Whole fixed-input digests are streaming identity checks only. Original gp, SRAM layout, provider ABI, physical MCU/PCB and actual device effects remain unresolved.

## Actual native evidence

Independent frozen-source C11 and C++17 crosscompilation produced raw ET_REL objects of 7188 bytes (C SHA256 ea89d013f3f289d57c759ff85f4388efb19f6ef6abde41df9e1aa9522ef3ef25; C++ SHA256 ea89d013f3f289d57c759ff85f4388efb19f6ef6abde41df9e1aa9522ef3ef25). These are raw compiler objects, distinct from the parent's 8852-byte standalone ld-r unit. Both languages passed the 15-body 356-byte deep check, all 15 pairs including real high addend -4, and all 236 literal bytes. Compiled RET-stub RED fixtures returned actual exit1 with all 15 deep bodies mismatching; GREEN returned actual exit0. The whole unit's 27 functions/746 bytes/59 relocations/1 export/17 UND are separately checked metadata. The peer's 12-body logic is not claimed as independently reviewed.

The genuine alias RED artifacts have exactly one missing C634 alias and preserve all 22 old TX function names/17 physical bodies/37 relocations. GREEN adds one strong GLOBAL HIDDEN 18-byte same-section/value/size alias without a new physical body. Both languages' alias units are 6768 bytes.

Independent full-platform parsing passed for C 74928 bytes (a44a818505c0ad946202f3092f1e07308b04f5f8f8ae424bc406833e5bf99354) and C++ 75048 bytes (ca8e59986f0203cb093bd38fb901d1c1dfbda76bd53e515d00061aeb64f3acc7). It retains old 214 FUNC names/200 physical bodies and all 14 old aliases; current is 242 names/227 bodies/15 aliases. Of 19 old raw objects, 18 retain exact SHA and only the TX alias container changes, with every old body/relocation/data preserved. Readonly 353 bytes and vector 82 words/62 target map stay unchanged. Old init 922E+44 (original925A) now binds to actually defined 1524E. New RAM and callback references stay UND; no physical memory allocation or target execution is established.

The initial plan guard changed only because the parent corrected one ownership sentence to put C516 explicitly under this deep scope. initial-plan.md reproduces the exact original digest, and plan-drift.json names both digests; the original static producer remains unchanged. The first expanded platform stdout preview was incomplete and is not proof. output-capture-note.md records the compact-output rerun that supplies the accepted complete platform-bindings.json.


