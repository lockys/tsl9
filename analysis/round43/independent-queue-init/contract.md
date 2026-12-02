# R43 independent queue initializer and scheduler consumers

The six independent ranges are908E..9102,1743A..17474,17474..174CC,17966..17998,17998..179CA,179CA..17A22. They contain45+22+30+17+17+30=161 instructions and116+58+88+50+50+88=450 bytes. Five companion queue routines are another reviewer's scope; full cohort434/1222 counts are unit metadata only. No17176/170xx, identity, protected dispatcher/constant or excluded callback body is inspected.

The oracle is the fixed Runtime V4.1.00 at base8000, SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, plus canonical SHA25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. audit_static.py retains six fresh read-only r2 decodes, matching every161 raw instruction and450 bytes. static-evidence.json records the exact sites, bytes and hashes, ten PC pairs, ten direct edges and six indirect ROM operations. Nothing is executed or emulated as target code.

The original source-baseline.json SHA256ad352d2cb0d12952ee8f93ebcf85986787829e0b6381bf1a6729903fcc6e28df was read and all244 listed product file sizes/hashes were verified at static-audit time. The then-current R42 product manifest is06c2b17e2e93ecc2a65dafeda4a39943407f079472aac02bfc52d9db1d0d69ba. The frozen prior target_scheduler_gpio.c/.h are separately hash-guarded as existing alias-source evidence; this worker does not edit them or the product.

## Relocations and bounded dependencies

| AUIPC / ADDI | Original target | Meaning established here |
| --- | --- | --- |
|9090 /9094|2000BE08|existing scheduler slots base, addend0|
|1745A /1745E|17474|callback address|
|17484 /17488|1743A|callback address|
|174BA /174BE|17474|callback address|
|17976 /1797A|17474|callback address|
|1799C /179A0|176CC|peer callback address|
|179BE /179C2|176CC|peer callback address|
|179E8 /179EC|2000C8A8|queue base, addend0|
|179F6 /179FA|174CC|peer task callback address|
|17A04 /17A08|176CC|peer callback address|

All ten own pairs are I-form ADDI consumers: require symbolic HI23/LO24, actual AUIPC anchors and original register/opcode bits. No S-form pair occurs in these six bodies. __tsl9_scheduler_slots must remain the existing shared UND; the observed queue base must be an explicit UND without allocation or invented layout. The115-byte zero-shaped call is an operand bound, not proof of complete ownership or a decoded C structure. Its address is immediately after the earlier observed268-byte RF-state interval; adjacency does not authorize merging allocations.

Direct edges are17462→908E,17498→1730E,174C2→9102,17984→9102,179A6→908E,179B2→1775E,179C6→9102,17A0C→908E,17A14→1775E,17A1E→17966. All are32-bit JAL;179B2/179C6/17A1E use rd=x0, the others ra. Preserve tail behavior and actual arguments. Existing1730E is already implemented, while peer176CC/1775E/174CC semantics remain outside this review. C612 is not entered or supplied a dummy native body.

The private existing tsl9_sgpio_register_9102 covers9102..922E,300 bytes. A single strong GLOBAL/HIDDEN alias must expose that same actual section/value/size and body for cross-object JAL references. A duplicate implementation, weak replacement, empty stub or unresolved alias is not equivalent. Its established old body/relocations must remain unchanged; this review requests alias identity/preservation rather than newly claiming scheduler semantic coverage.

##908E..9102: cancel the first matching scheduler slot

The16-byte frame saves s0 at+8,s1 at+4,ra at+12, in that instruction order. The function sets s0=0,s1=2000BE08 and scans15 slots with stride12. Every iteration freshly LW-reads callback word+4 and compares raw32 to incoming a0. It tests neither word0 nor an active flag and adds no null-callback guard. Thus a zero search pointer can match an empty callback slot. Only the first match is processed; there is no search for all matching callbacks.

On a match, it computes index*12, freshly LW-reads payload word+8 and, only if nonzero, freshly LW-loads pointer40068 at90BA then JALRs at90BC with the payload pointer in a0. It does not inspect or copy payload contents. Following return, it recomputes index*12 and event bit1<<index, then restores old s0 and ra before the later shared-state changes. Fresh LBU gp+174 supplies a0; event a1 is explicitly narrowed to low16. It writes SW zero to callback word+4 at90DC, then SW zero to payload word+8 at90E0. Word0 is left untouched.

Only after both stores does90E4 freshly LW-read t1 from4005C. It restores s1,sp and JR t1 at90EC, retaining the original ra as the tail return linkage. A match therefore returns the actual tail callee scalar, not a synthesized success1. A no-match scan reaches90FC, sets a0=1, restores the frame and RETs. The observed maximum slot access is within the15-by12 interval, but that does not establish a valid new allocation or concurrency safety. A nonreturning free/stop callee preserves earlier prefixes without rollback.

##1743A..17474: RF completion callback gate

It loads pointer40058 before allocating the16-byte frame, saving s0/ra and copying raw32 input a0 to s0. Before the call it prepares a2=2,a1=1 and fresh LBU gp+108 as a0, then JALRs at17450. No scheduler status branch follows.

If saved raw input is nonzero, it returns the actual40058 scalar without reading gp+378. Otherwise it freshly LBU-reads gp+378; a nonzero gate skips cancellation. Only when both input and gate are zero does it prepare callback17474 and JAL908E at17462. After that returns it SB-writes1 to gp+378 at17468 regardless of cancellation's return scalar. The final a0 is the last actual callee result, not the gate byte or a forced success. If any callee does not return, later reads/writes do not occur.

##17474..174CC: producer and byte-wrapped retry counter

The complete producer begins17474. Its actual JAL1730E is17498;17496 is the preceding ra store. Earlier sealed R42 prose is preserved unchanged and is not used as an address oracle.

The32-byte frame saves only ra at+28. At1747E it SH-writes0x62B5 tosp+12, producing the two little-endian bytes B5,62. It then prepares a0=0xB562,a1=21,a2=15,a3=sp+12,a4=2,a5=callback1743A. The existing1730E contract distinguishes flags from copy length:1730E saves original a2 as flags in a7;17324 moves original a4 to the copy's a2;17352 moves original a3 source to a1;17376/17382 fresh-load/call ROM4004C. Thus this caller supplies flags15 and copy length2, with both source bytes sp+12..13 initialized by its halfword store. There is no established read ofsp+14..26 by this call. The a4=2 instruction is17482;1747E is the halfword store. Do not widen the store, invent a15-byte copy or alter either scalar operand. Actual resident ROM effects and pointer retention beyond the frame remain unverified.

If producer a0 is nonzero, the function skips counter work and returns that raw scalar. Only on zero does it fresh-read gp+377, add1, mask low8 and SB it back before testing the new value against4. Values greater than4 return with the producer's existing zero a0. Values0..4 prepare a3=0,a2=500,a1=0,a0=callback17474 and JAL9102 at174C2, returning its actual scalar. In particular byte255 wraps to0 and schedules. This is not an unconditional globally bounded retry count; external calls/resets and byte wrap remain possible. No status validation or artificial saturation is added.

##17966..17998: gated scheduling with fresh returned flag

The entry freshly LBU-reads gp+378. If it is nonzero, the17992 tail freshly reads that same byte again and RETs; the first observation is not cached as the return value. If entry was zero, a16-byte frame is created and arguments become a3=0,a2=100,a1=0,a0=callback17474. After saving ra at+12, it SB-writes zero to gp+377, then JAL9102 at17984. It restores ra, fresh LBU-reads gp+378 at1798A, restores sp and returns that byte. It returns neither a forced0/1 nor the scheduler scalar. The flag may change across the opaque call or between the two no-frame reads; original load order must remain.

##17998..179CA: raw-input toggle and two tail paths

For any nonzero raw32 a0, it makes a16-byte frame, prepares callback176CC and JAL908E at179A6. After return it restores ra, sets a1=0,a0=1, restores sp and JAL x0 tails to peer1775E at179B2. It does not interpret cancellation's return or synthesize a post-tail result.

For zero a0, it allocates no frame, sets a3=0,a2=1500,a1=0,a0=callback176CC and JAL x0 tails to existing9102 at179C6. The two tails preserve incoming linkage and only explicitly prepared argument registers; do not invent zeros for other registers or insert a local epilogue/return. Delay operands100/500/1500 are reported as caller values, without a new wall-clock/timing claim.

##179CA..17A22: queue initialization and chained start

The16-byte frame saves s0 at+8 and ra at+12, with s0=40000. At179D2/179DE it freshly reads/calls40048 with a0=gp+376,a1=0,a2=3. After return it freshly reloads40048 at179E0 and calls at179F0 with a0=2000C8A8,a1=0,a2=115. The two zero-shaped calls are separate; they do not prove RAM zero effects independently of the actual ROM binding.

It then fresh-loads40080 at179F2 and calls with peer callback174CC at179FE. The returned a0 low8 is SB-stored to gp+108 at17A00 with no error/FF check. Next it prepares callback176CC and JAL908E at17A0C, then a1=0,a0=1 before JAL peer1775E at17A14. After that returns, old s0/ra/sp are restored and17A1E JAL x0 tails to17966. A later registration/task/callback success, buffer lifetime or final initialized state is not implied by the supplied operands. Earlier state prefixes are not rolled back if a callee does not return.

## Findings and limits

Confirmed static facts are tied to exact instruction sites in static-evidence.json. The first-match cancellation, raw return scalars, conditional live flag rereads, byte counter wrap, two-byte caller buffer, distinct flags/copy-length operands,10 PC pairs and10 direct edges are preservation requirements. No native source fix is requested by this independent analysis. Later native sections below record actual fixed inputs and independent compilation.

SDK ROM names may conditionally describe zero/free/start/stop/register roles, but fresh pointer operands do not bind physical ROM/version or prove completion, memory ownership or callback lifetimes. No broad R9 nested-slot trace is read. Peer queue algorithms/lookup table, C612 and excluded bodies remain opaque here. Native instruction equality, eventual alias closure and static data preservation do not establish actual scheduler/RF behavior, a final memory layout, full firmware reconstruction or OTA flashability.

## Independent native unit RED/GREEN

After the parent's actual unit RED/GREEN freeze, this worker native-copied the immutable flat red-snapshot C/header/verifier and fixed GREEN C/header/verifier. snapshot-manifest.json records all six copies and their actual copy phase; it does not claim that this worker copied them before the parent changed GREEN. parent-native-freeze-unit.json and parent-self-reference-diagnostic.json preserve two additional parent records as provenance, not independent behavior oracles. native-bindings.json supplies only actual source linkage names.

RED C SHA256 isc34435c216c43371cda33b20a6083b0535ca16cd0dfa97609db0aa8dd4679b61; GREEN C SHA256 is3a51742669cc7211302697e0629c3da6f08ea278f8d54dcdbbf41c04ebad3dca. Header SHA256 is34dadf3d5be260663198bb2e0f8de3f024b6ff84fb3460a40b447f705bba8021 and parent verifier SHA256 isab47ffc8c3c01c9efcaa2542068c803dfe6bb9468d3c141ae154c723f61d453a. The archived parent verifier is not executed by this worker.

The first independent RED attempt incorrectly required the six GREEN undefined references in an empty-RET fixture. Its compiled objects, actual metadata assertion failures and initial checker are retained in initial-red-metadata-diagnostic.json and initial-red-metadata-verifier.py; these failures are not counted as valid behavior RED. Inspection confirmed the genuine fixture emits no UND/relocations, so only the RED metadata expectation was corrected. GREEN still strictly requires all six actual UND dependencies. The exact raw/call/PC-pair behavior oracle was unchanged.

The final independent verifier compiles C11/C++17 freestanding RV32IMAC_Zicsr/ILP32 with Clang18, warnings as errors and no relaxation. Both REDs now report actual exit1 and six expected body mismatches; raw objects are2012B, SHA2562f20341339ff543bcb91e77b7170408c90dde95070217a08a2d8980bcfe7cae8. Both GREENs report actual exit0, all six original bodies/450B, ten I-form pairs and ten direct edges correct. Raw GREEN objects are5412B, SHA256009acc8fc4fb442b4cc46487f69e245aa1beb61ca517cf9ae850d13a9b452267. Parent6364B ld-r units are distinct artifacts. Final exits[1,1,0,0] are retained in execution-status.json.

GREEN whole-unit metadata is11 functions, two public symbols, six UND dependencies,58 relocations and zero allocated non-executable/writable data. Peer five-body behavior is not included in this independent claim. The six dependencies are existing scheduler slots, actual1730E, required hidden scheduler9102 alias, new queue base, opaque C612 and opaque lookup table. No dummy body/data allocation is supplied.

Exactly120 bytes are normalization ranges:80 bytes in ten PC pairs and40 in ten JAL instructions. Target identity, zero addends, actual LO anchor and opcode/register/rd bits are checked separately. The other330 bytes, including all six ROM operations, branch prefixes, stack accesses, two-byte payload, state stores and fresh rereads, match literally.

In particular174BA/174BE emits actual R23/R24 at offsets70/74 of the handshake function. HI targets that same actual defined function with addend0; LO resolves to its actual AUIPC anchor; a0 register/opcode bits match the original. This proves the parent's explicit.reloc representation retains a linker-controlled self-reference rather than omitting the pair after assembler-local resolution. It does not prove target execution or callback lifetime.

## Caller-contract correction before final sealing

An earlier analysis incorrectly treated a2=15 as the producer payload length. This was an inference error, not an original-instruction discrepancy. The sealed R42 independent-rf-flow README, line19, states that ROM4004C receives original a4 as full32-bit length and original a3 as source. Five original-byte/canonical anchors for that already-reviewed callee are now separately retained alongside the corrected six-body evidence; they do not change the161-instruction/450-byte deep scope. The corrected actual copy is2 bytes with flags15. caller-contract-correction.json explicitly labels the prior static/native input receipts in superseded-call-contract as superseded; no such archived mistaken inference is a current finding. Native source, raw body/call/PC-pair oracle and normalized ranges were not changed. Current independent unit receipts are refreshed against the corrected static input identities before sealing.

## Independent scheduler alias RED/GREEN

alias-snapshot-manifest.json retains six native RED/GREEN source/header/verifier copies plus the parent's four alias receipts and platform freeze record. This worker compiled its own alias checks; the archived parent scripts/receipts are provenance. Both alias REDs exit1 only because the required alias is missing, with all seven existing scheduler/GPIO bodies and all ten relocations still equal to the immutable R42 object. RED raw objects are2576B, SHA25676bd09393aac967f4ec5b8d7d5145b2b84f40d344d01b0c614717d9cb8adb81e.

Both alias GREENs exit0. Raw objects are2632B, SHA25663f23db15f866a0f717e90d9e2aae68cc7608000647ef1ff95f19e9326c6e299. The sole new alias is STT_FUNC, strong GLOBAL and HIDDEN,300 bytes, with the same actual section/value/size/body as tsl9_sgpio_register_9102. There remain seven physical bodies; no duplicate implementation appears. Parent3112B ld-r alias units are distinct artifacts. alias-execution-status.json retains actual exits[1,1,0,0]. This is alias identity and old-body preservation, not new independent scheduler semantic coverage.

## Independent full-platform preservation and phase

platform-input preserves30 source/header/verifier dependencies and two compact parent receipts, with32 exact copies recorded by platform-snapshot-manifest.json. The fixed original BIN is hash-guarded, not duplicated. audit_bindings.py independently parses the actual retained C/C++ ELF objects and R42 reference objects; no target execution or omitted producer stdout is used as evidence.

| Platform | C | C++ |
| --- | --- | --- |
| Bytes |45560|45680|
| SHA256 |486d58d7b59d5096b00f7f6f53fc4f46d3a6b36ef1f0e627d390686123d09051|14a879bb5e2cc458c5f1b07ee6e5e213d71ad8021fe0b50f31d4df00dcd8e242|
| Definitions / UND / relocations |28 public+3 hidden /39 /367|same|

Both platforms pass all six own bodies/450B, ten PC pairs and ten direct edges, including the self pair and all callee targets. Existing init922E R17 at offset60 now binds to actual179CA. Existing1730E and the strong hidden9102 alias are defined; scheduler slots, new queue, opaque lookup and C612 remain UND without dummy data/functions. Three hidden aliases are each separately proved to share their actual existing body.

All135 prior physical bodies/137 FUNC names preserve literal bytes. Of13 old raw objects,12 complete SHA values are unchanged; only target_scheduler_gpio changes for the alias, preserving all seven old bodies and every relocation/data byte. Current physical/function-name counts are146/149, including three aliases. The82-word vector block,62 target identities and353 readonly bytes (12 clock+328 vector+13 advertising) are unchanged. No writable allocation, extra readonly allocation or RELAX relocation appears.

The parent's failed pre-explicit-reloc self-reference attempt has exact historical C preimage preserved as parent-diagnostic-self-source.c,33329 bytes, SHA25600cb41c4341f7c16f97aab26942b32ecd2ab026420bd89cc396c6a3bb53393d2. It matches that diagnostic's source guard; current GREEN3a5174 is not substituted for the historical source. The diagnostic is a retained failed attempt, not a passing/current proof.

Final sealing takes place after the parent's R43 product copy: observed current manifest a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49, with249 files/184 inputs reported by the parent. This worker reads the actual current manifest hash but does not claim an independent full249-file product audit. The original06c2 R42 producer/baseline phase is preserved through prior-product/export-manifest.json and the original244-file static attestation. Neither phase is rewritten or attributed to this worker, which never edits the product. Remaining39 dependencies, physical ROM/ABI/layout/callback conditions and OTA format still prevent a flashable-firmware claim.
