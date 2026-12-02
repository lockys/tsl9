# R44 independent transmit-front contract

Deep scope is exactly8202..8214,8214..823E,C544..C612,C612..C634,C634..C646,12864..128BA,189F8..18ACC:217 instructions and616 bytes. An early message's716-byte sum was a transcription error; every actual endpoint delta and the checked sum are18+42+206+34+18+86+212=616. The current whole unit is17 bodies/1728B/616 instructions after the peer identified a separate16750 entry. Peer10 SPI/memset bodies and their8518 resynchronization/local computed jumps are metadata only here.

The fixed Runtime V4.1.00 oracle is SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, mapped at8000; canonical SHA256 is82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. audit_static.py freshly decodes all seven complete ranges with read-only r2, verifies every instruction boundary/byte against canonical and raw, and preserves all217 records in static-evidence.json. No canonical resync or modification is needed in this own scope. All249 original product baseline sizes/hashes were checked while current R43 manifest wasa72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49; source-baseline SHA256 is869f87980d37d6e4e453a6aa42b81f27aaa80b1f4be655c8e4e84fb050d23de0.

There is one external PC pair: C628 AUIPC a0/C62C ADDI a0 resolves to2000C28C. It must remain symbolic HI23/LO24 with a new explicit data UND, addend0 and the actual AUIPC anchor. This is600B after2000C034; the existing nominal32x12=384-byte CAN-slot interval does not cover it. Do not substitute slots+600, infer slot50, allocate a guessed record or infer overall capacity from an unbounded copy operand.

Own direct edges are C5EC→12864 (4B JAL x0), C632→C544 (2B C.J x0),1286E→8214,128A6→189F8,128B4→168F0 (the latter three4B JAL ra). C632 specifically requires R_RISCV_RVC_JUMP45 and original C.J opcode/rd0, rather than a widened4B jump or C.JAL. The other four use R17. Internal branches and post-RET tails are not replaced by external edges. Peer168F0 is not semantically reviewed here.

##8202 and8214: raw-index clear and gate

8202 sets a5=2 and performs an unsigned comparison against full raw a0. Inputs above2 immediately RET without a state write. For indices0..2 it SB-writes zero to gp+193+index and RETs with a0 unchanged. There is no input truncation to8 bits or synthesized boolean result in this body.

8214 first LW-reads a pointer from gp+84 and LBU-reads pointer+4, even before validating the requested index. If that byte's bit3 is set it returns0. Otherwise raw unsigned a0>2 also returns0. Only a valid index then reads gp+193+index and returns1 if the byte is less than3, else0. Reordering the index guard ahead of the pointer read, adding a null check or naming this state a vehicle capability would exceed the evidence. There is no increment, wait or hardware action in these bodies.

##C612 andC634: seven-byte scratch operations

C612 freshly LW-loads pointer4004C before allocating its16-byte frame and saving ra at+12. It passes a1=original incoming a0,a2=7,a0=gp+220 and JALRs atC624. After return it restores ra, computes the symbolic2000C28C output pointer, restores sp, and uses the original2B C.J tail atC632 toC544. No local post-tail processing or forced success result occurs. Actual ROM copy effects, overlap behavior and source lifetime remain unbound.

C634 freshly LW-loads t1 from40048, prepares a2=7,a1=0,a0=gp+220, then JR t1 atC644 without a local frame. It is a tail call; no extra zeroing, readback or local return-status conversion follows.

These operand lengths cover gp+220..226. C544 nevertheless performs actual32-bit loads at gp+224, spanning through gp+227, which those seven-byte calls do not initialize. The subsequent computations in this scope consume only bits0..14 of that second word, so the eighth byte is read but does not feed the observed masked calculations. Both facts matter: preserve original LW widths and every fresh read, but do not falsely claim that the eighth byte affects the computed output. Do not enlarge the copy/zero to8 bytes or replace the word operations with a cached narrow field.

##C544: ordered scratch-to-record mutation

There is no frame or local call. It sets a4=gp+220 and freshly LW-reads word0 atC548. If bit9 is clear it RETs, preserving a0 as the original output pointer. If set, it freshly reads word0 again atC550 and tests bits10..15. A nonzero result triggers another word0 read atC55C plus a fresh word4 read atC562; it combines word0's upper16 bits with word4's low8 shifted16, then SB-writes the resulting low three bytes to record+4,+5,+6 in that order and sets a3=1. With a zero header selector a3 remains0 and no such stores occur.

Next C580 fresh-reads word4 bits8..12. If zero, only a3=1 takes the later length/check path; otherwise it returns. A nonzero selector follows the mode arithmetic below, with repeated fresh reads deliberately retained. Do not hoist word0/word4 into one immutable scratch snapshot: a0 may alias the scratch, earlier byte stores can affect later loads, and external changes are not ruled out.

For the nonzero mode path, C588 rereads the selector. If at most10, C594 rereads it yet again, multiplies by10 and adds the first live record+7 low7 bits. The sum is narrowed to low8 atC5AA before an unsigned cap at100. If the C588 selector exceeded10, C5F0 rereads it; values over20 select zero without the arithmetic. Otherwise C5FE rereads once more, subtracts10 as raw32, multiplies by10 and rejoins the low8/cap path. Fresh selector values need not equal earlier branch values; preserve modulo32/low8 behavior rather than assuming a stable1..31 mode.

AtC5C0, record+7 is LBU-read a second time to obtain its current high bit; the selected low7 value is combined with that later high bit and SB-written atC5CE. Do not preserve the high bit from the earlier arithmetic read. Then C5D2 freshly reads record+2. Zero returns after retaining all earlier record stores. Nonzero fresh-reads scratch word4 again atC5D8, extracts bits13..14, fresh-reads record+8, preserves its upper6 bits and SB-writes the new low2 bits. It then JAL x0 tails to12864. There is no rollback of mutation prefixes or independent guarantee of a transmission.

##12864: gate, live descriptor and alternate route

The48-byte frame saves s0 at+40 and ra at+44, with s0 holding the original record pointer. It calls8214 with a0=0. A false gate returns that actual zero through the epilogue with no record read or descriptor construction. A true gate freshly reads record+11. Nonzero chooses the peer168F0 route with the record pointer; after its return the shared epilogue preserves that actual raw scalar. The original RET at128B0 is not the function boundary: the alternate128B2..128BA tail is included.

Only record+11=0 builds the controller descriptor atsp+12. It first LHU-reads record+0 and LBU-reads record+2 into a2. The exact store order is SH zero atsp+20 (descriptor+8/9), SW zero-extended halfword atsp+12 (descriptor+0..3), then SB a2 atsp+22 (descriptor+10). Descriptor+4..7 and other untouched stack bytes are not initialized by this body. A whole-structure zero or a detached host descriptor would change that contract.

After those stores it freshly LW-loads4004C at12890, sets a1=record+3,a0=sp+23 and JALRs with the actual raw LBU length in a2. This is a direct ROM copy operand, distinct from the earlier RF producer's flags/length wrapper. There is no visible clamp8 or total-frame bound. Long copies can reach saved state or outside the frame; no stronger capacity is inferred from a candidate SDK layout. Following return it calls189F8 with a0=40006400,a1=actualsp+12, then returns the actual callee scalar.

189F8 always reads eight payload bytes at descriptor+11..18 when a bank is selected, independent of the masked descriptor length. If the copy initializes fewer than8 bytes, remaining payload bytes are not initialized by this caller. Conversely the copy length can exceed8. These are concrete read/copy mismatches and bounds unknowns, not permission to clamp/zero/repair original behavior or a claim of bytes observed on a bus. Descriptor+4..7 remain uninitialized here, but the explicitly zero mode byte selects the standard-word path unless an unproven callee effect changes it.

##189F8..18ACC: complete controller MMIO body

There are no calls, local frame or execution observations. The function freshly LW-reads base+8 up to three times: bit26 selects index0; otherwise a second read's bit27 selects1; otherwise a third read's bit28 selects2. If all respective tests are clear it returns scalar4 without descriptor reads or controller writes. It does not repeatedly poll, retry or revisit a higher-priority bank after a later status change.

For a selected index, a5=base+(index<<4). It LW-reads register+384, retains only bit0 and SW-writes that value at18A26. Then it LBU-reads descriptor+8 followed by+9. With mode byte0 it LW-reads descriptor word0, shifts left21, ORs the raw+9 byte and a fresh register+384 read, and stores. With any nonzero mode it uses the post-RET tail at18ABA: LW descriptor word4, shift left3, OR raw+9 and the raw nonzero+8 byte plus a fresh register+384 value, then rejoin the store at18A40. It does not normalize mode to a boolean or clamp either identifier word. All32-bit arithmetic/truncation remains native.

Next it LBU-reads descriptor+10, masks low4 and SB-writes that byte back to the descriptor at18A4A. This input mutation precedes the MMIO length updates. It LW-reads+388, clears its low4 and SW-writes; then freshly LW-reads+388 again, ORs the previously masked length and SW-writes again. Do not merge those operations into one write or suppress the intervening fresh read.

Payload read order is descriptor+12,+11,+13,+14, then SW packed little-endian bytes11..14 to register+392; next+16,+15,+17,+18, then SW packed bytes15..18 to+396. The unusual read order is real and must survive aliasing; an eager memcpy or ascending-byte load rewrite is not equivalent. Finally it freshly LW-reads register+384, ORs1, SW-writes at18AAA, and returns the selected index. Both early bank tails18AB2/18AB6 and the extended-word tail18ABA are included after the first RET. No result validates physical transfer completion.

The offsets/bit patterns are consistent with controller mailbox programming, but actual controller type, operating state, MMIO effects, MCU/pins, resident ROM and physical bus behavior are not established here. Even descriptor length values9..15 are retained by the low4 mask, while exactly8 payload bytes are read. Do not substitute a physical CAN/SPI interpretation for the native contract or infer vehicle features.

## Native evidence boundary

The parent has now fixed the unit API for later native snapshots and independent RED/GREEN checks. Own behavior coverage remains seven bodies/217 instructions/616B; the whole17-body/1728B cohort is metadata only. Existing81B0/129D8 must be shared by real strong hidden same-body aliases, not duplicate or dummy implementations. Their semantics and peer SPI/memset details are outside this review. No original/rebuilt execution/emulation, network, install or hardware activity is authorized or performed. Final memory layout, ROM binding, V4.1.60 differences, full/hybrid architecture and physical OTA flashability remain unverified.

## Independent native unit RED/GREEN

snapshot-manifest.json retains six exact native copies of the immutable parent RED C/header/verifier and fixed GREEN C/header/verifier, taken after the parent's actual unit freeze. It also retains the parent-native-freeze-unit.json provenance record. The archived parent verifier is not executed by this worker. RED C SHA256 is8861843054ef3eca571b4b7614dc6e0a15f894529e9368d97f4d07d2d98ac8bf; GREEN C SHA256 is4e97772c41ccf97b673e432fefcceec60b989072fc712b9f4a070f46992ba06c. Header SHA256 isb8c92478707bd4bad45a7d20014afd659ac3f815cd891c7e6f4c86eec915acbf; parent verifier SHA256 isb1691109753b9b3841adffb3981b233ae438c7474d65e62ddcb95fc6027e3356. Actual source linkage names in native-bindings.json are metadata; original bytes remain the oracle.

The independent verifier compiles frozen C11/C++17 with Clang18 for freestanding RV32IMAC_Zicsr/ILP32, warnings as errors and no relaxation, and parses ET_REL output. No original or rebuilt output executes. Both wrong-RET REDs actually exit1 with seven scoped mismatches; raw objects are2620B, SHA256bb7220e0522099500ed94222bfa5adf0fa4da6c1b3a0a12ab312386cfcaf6c19. The genuine RED fixture has no UND or relocations; unused extern declarations are not falsely treated as actual references.

Both GREENs actually exit0 and pass all seven original bodies/616B, the sole external PC pair and five direct edges. Raw objects are5416B, SHA2564c22f1abd193cab4fa228fdc5d6c80a69fc56db054dd222b69b979f73ce16d62. The parent's6496B ld-r units are distinct artifacts. Whole-unit metadata is17 functions/1728 code bytes/four public definitions/three UND/37 relocations, with zero allocated non-executable/writable data or RELAX relocation. Exact peer10-body semantics are not included as independent coverage.

Exactly26 bytes are normalized after separate target/opcode/register checks:8 bytes in C628/C62C,16 bytes in the four4B JALs and2 bytes in C632. The other590 bytes match literally, including every original scratch read/mutation, gate/stack field, direct ROM/MMIO operation and post-RET tail. C632 specifically emits one R45 at offset32 of actual C612,2 bytes with C.J funct3/quadrant and implicit rd0; its target is the actual defined C544 body. The C628 HI23/LO24 targets the sole new __tsl9_can_status_record UND, addend0, and its actual AUIPC anchor. No alias to old slots, table allocation or invented MMIO completion is introduced.

## Independent shared-alias artifact checks

alias-snapshot-manifest.json preserves six native RED/GREEN peripheral C/header/verifier copies and five auxiliary parent records. audit_alias_artifacts.py independently parses the parent's genuine retained RED/GREEN ET_REL artifacts; it does not recompile them or execute target code. Every source identity from each producer is hash-checked against the exact frozen RED/GREEN preimage, rather than substituting current GREEN C for a historical RED source. Existing six peripheral bodies and all46 relocations are compared against immutable R43 raw objects using effective function/anchor identities across ld-r representation changes.

The independent checker actually exits[1,1,0,0] for RED C/C++ then GREEN C/C++. Each RED unit is4144B, SHA256aafad0b1bb5615e27db40d7a50110d8617eeea47752ff8bda29d023e77a877b2, and fails only the two missing aliases while preserving all six old bodies/relocations. Each GREEN is4240B, SHA2567be98d307ac75184a0ac271b54aeb42de345d94e6a0c9a750f313876d536c432. Both aliases are strong GLOBAL/HIDDEN STT_FUNC, with actual same section/value/size as the existing targets: clock81B0 is the full26-byte body, not just its first6 bytes; enqueue129D8 is92 bytes. There remain six physical peripheral bodies, with no duplicate or stand-in. This is metadata/body-preservation evidence, not new independent semantic review of the old clock/enqueue routines.

## Independent full-platform preservation

platform-snapshot-manifest.json retains34 exact native copies:32 C/header/verifier dependencies and two compact parent platform receipts. The original BIN is hash-guarded without duplication. audit_bindings.py independently parses actual C/C++ platforms, old R43 references and all raw component objects; it does not treat truncated producer output or the parent's old expected-UND assertion as proof.

| Platform | C | C++ |
| --- | --- | --- |
| Bytes |51104|51224|
| SHA256 |53f2cbc37ac90ce1255eb1e865849b4c2d9dfeefcaa4bd044d6bcd3c663dc81a|62d2384df58c1ef45bd3932dc0f95bbb28f364b5a4351c7e6a5f496823a2acab|
| Definitions / UND / relocations |32 public+5 hidden /36 /404|same|

Both platforms pass the seven own bodies/616B, one PC pair and five direct edges. Four previously unresolved public entries now bind to actual defined functions at all five old caller sites. __tsl9_can_status_record remains an explicit standalone UND, with no allocation or alias to CAN slots. All five hidden aliases are separately checked for same actual section/value/size/body.

All146 existing physical bodies/149 FUNC names retain literal bytes. Of14 old raw component objects,13 SHA256 values are unchanged; only target_peripherals changes for the two aliases, preserving all six old bodies, every old relocation and allocated data. Current physical/name counts are163/168, including five aliases. The observed82-word vector block and62 relocation target identities remain unchanged, as do353 allocated readonly bytes (12 clock+328 vector+13 advertising). There is no extra readonly data, writable allocation or RELAX relocation. This does not establish physical IRQ count, MMIO success, final memory placement, controller/vehicle behavior or flashability.

The final seal occurs after the parent's guarded R44 product copy and before analysis copy. The actual current manifest is95cc39f82c30288d2a05115b316fa60fa26df53a9c581df6b3b85ac78b082f7f (parent reports254 files/187 inputs). The original native producers and initial249-file attestation retain their actual R43 a72e130a phase, authenticated against prior-product/export-manifest.json rather than substituted with the new current manifest. This worker reads current/prior hashes and does not claim a full current254-file product audit, root-verification completion or a product write. It has only authored its own independent-transmit-front evidence directory. Source/native identity, remaining36 dependencies, controller/core/ROM/layout and OTA limits remain separate from the parent's product-delivery state.
