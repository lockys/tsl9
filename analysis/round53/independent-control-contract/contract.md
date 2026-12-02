# R53 independent control-support contract

Fixed input is server Runtime V4.1.00, base0x8000, SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. It is not evidence of physical V4.1.60 equivalence. Canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8 is immutable.

Evidence is static-evidence.json: eight independent fresh r2 commands, every instruction's original raw bytes, widths, opcode/type and canonical equality. The eight complete intervals contain104instructions/284B. candidate-comparison.json independently agrees with all104 parent-captured instructions. The initial plan guard binds exact historical-producer/plan-before-rf-alias.md; the later addition of a shared1049A alias is not a raw-oracle change.

No original data contents, downstream bodies, target execution/emulation, network or hardware are used. The identified operands at1041A and1051C remain opaque address carriers: an operand flowing toward an indirect JALR does not establish a target's body, code boundary/type, ABI or physical validity.

## Numeric memory origins and relocations

Eight genuine PC pairs are derived from raw instruction arithmetic, not copied source names:

| HI / LO original sites | Target | Low instruction | Representation obligation |
| --- | --- | --- | --- |
|8282 /8286|2000BFB0|LBU|existing stateBFB4 addend−4; HI23/LO24_I|
|82AC /82B0|2000C1B4|ADDI|existing stateBFB4 addend+512; HI23/LO24_I|
|1056E /10572|2000BFB0|LBU|stateBFB4−4; HI23/LO24_I|
|10578 /1057C|2000BFB0|SB|stateBFB4−4; HI23/LO25_S|
|106A0 /106A4|2000BFB4|SB|stateBFB4+0; HI23/LO25_S|
|106AC /106B0|1049A|ADDI|real shared already-reconstructed body alias; HI23/LO24_I|
|106D6 /106DA|1063C|ADDI|new private body; true HI23/LO24_I despite original AUIPC0|
|107B4 /107B8|1041A|ADDI|opaque address carrier, undefined/no allocation; HI23/LO24_I|

Each LO must anchor its own actual AUIPC. Low instruction opcode/register bits must remain exact, including the two SB encodings. The shared BFB4 name establishes only numeric origin/addend relationships, not a struct, extent, allocated RAM, alias freedom or valid physical layout.

All eight external direct edges are4B JAL: four rd1 calls and four rd0 tails. Two compressed internal C.J instructions,82C6→82C0 and10690→1066A, remain literal local controlflow rather than external linker edges. There are no GP accesses inside these eight bodies. All indirect target/ROM reads remain unproved runtime dependencies.

##8282..8294: threshold predicate,5instructions/18B

The function forms2000BFB0, performs one fresh unsigned byte load, computes SLTIU(value,4), then XOR1. Its a0 return is exactly0 when the observed byte is0..3, otherwise1. No other memory write occurs and there is no callee. Do not return the raw byte or infer a state-change success.

##829E..82C8: raw12-byte record transfer wrapper,16instructions/42B

Let entry a0=selector S, a1=index I, a2=external address P. At829E/82A2, LUI+LW reads a32-bit target from0x4004C into t1 BEFORE multiplication, pointer construction or selection. This read is fresh on each entry; do not cache or replace it with an assumed host memcpy contract.

At82A8, a1 becomes low32(I*12). At82AC..82B8, form record address R=low32(0x2000C1B4+low32(I*12)). a4 preserves P and a2 becomes12. There is no index bound, pointer/span/alignment/null check, or overlap check.

If S is nonzero, final a0=P,a1=R,a2=12; if S is zero, final a0=R,a1=P,a2=12. The remaining live operands include a3 unchanged, a4=P,a5=R and t1=the fresh ROM-loaded value. Both paths converge at82C0 JR t1; the zero path reaches it via the included82C6 C.J. RA and SP are not changed by this wrapper, so the ROM target receives the original return address. Eventual a0, transfer completion, byte-copy order/overlap behavior and faults are the opaque target's responsibility. “Copy-in/out” is a convenient operand interpretation only; no ROM body or physical binding was read.

##10564..10586: bounded-by-first-read counter update,12instructions/34B

Frame16: decrement SP, save RA at SP+12, and call8282 at10568. If its a0 is nonzero, skip all update instructions and restore/return that1.

If the first predicate returned0,1056E/10572 freshly forms and rereads the same byte. Increment its32-bit temporary by1 and10578/1057C store only the low8bits back. The two reads are intentionally not collapsed. If another writer changes the byte to255 between them, the second load permits255→0. There is no second threshold clamp.

After the second load/store, a0 is still the original predicate0; the function restores RA/SP and returns0. Thus it returns the first threshold predicate, not the new counter and not a success code. Without intervening writes, a first value3 updates to4, then a later call's predicate can be1. The original order/register effects remain literal. Frame bytes0..11 are not initialized here.

##1063C..10642: zero-valued first operand tail,2instructions/6B

LI a0,0 then4B JAL rd0 to105C8. This is not proof of a zero-argument C prototype: a1..a7 stay live. RA/SP are untouched. Any eventual return value/effect comes from unresolved105C8; do not introduce a local RETURNED-success value.

##10642..10692: indirect predicate, unsigned counter threshold and tail,32instructions/80B

Define entry operands C=a0 (byte counter address), T=a1 (raw32 threshold), X=a2 (eventual tail a0), F=a3 (indirect target operand), A=a4 (indirect first argument).

Frame32 stores old s0 at+24, old s1 at+20, RA at+28, and T at+12. Set s0=C,s1=X,a0=A, then JALR a3 at10652. Other argument registers retain live entry values at this point; no five-argument C signature or target ABI is established. JALR's architectural target uses the source register with lowbit cleared. SP/s0/s1 preservation across the unknown target is an ABI requirement, not verified behavior.

Let the indirect call return raw a0=R, assuming it returns normally and preserves required saved state.

- If R=0,1068C SB zero at C, then10690 C.J to the shared epilogue1066A. It returns a0=0.
- If R is nonzero,10656 freshly reads U8[C] AFTER the indirect call. Compute n=(byte+1)&255. Only then1065A reloads T from SP+12. At10662 compare unsigned n>=T. If false, SB n at C, restore RA/s0/s1/SP and return the original R still in a0.
- If n>=T,10674 SB zero at C, set a0=0, call existing8202 at1067A, restore original s0/RA, move saved X into a0, restore s1/SP, and tail105C8 at10688. The downstream raw result/effect is unknown. The earlier R is not returned on this path.

T is full unsigned32, not a byte/signed integer. T=0 makes this comparison true for every n. T>=256 makes it false for every locally derived n. Counter255 wraps to n0 BEFORE the comparison; no saturation. Counter and stack reload order matter if an indirect callee or unusual alias modifies them. There is no proof of pointer validity, atomicity, synchronization or nonalias with the frame; do not add guards or silently cache reads.

The early RET at10672 does not end the complete body. Both the10674 threshold tail and1068C clear-and-epilogue tail are part of the scope. No body at8202 or105C8 is inspected in this audit.

##10692..106B8: raw delay and scheduling tail,12instructions/38B

Entry raw32 a0=D. If D=0, replace it with1; every other bit pattern is retained. At1069A MUL produces a2=low32(Dnormalized*1000), not a saturating or signed positive duration.

At1069E..106A4 write byte1 to2000BFB4 BEFORE setting the scheduler argument registers. Then set a3=0,a1=0,a0=address1049A and tail9102 at106B4. Therefore the observable first four scheduler operands are (1049A,0,low32(Dnormalized*1000),0). There is no scheduler result check or local success return.

Nonzero input0x20000000 yields product0 modulo2^32; zero normalization occurs before multiplication and does not guarantee nonzero elapsed units. Input0xFFFFFFFF retains its raw bit pattern and gives low32 product0xFFFFFC18. These are arithmetic consequences, not target execution. Address1049A binds the existing private20B native body through one strong-hidden alias; this audit does not read or duplicate its original body.

##106B8..106EC: indirect result preservation and conditional schedule,21instructions/52B

Entry a0=F (raw address operand), a1=A. Frame16, move F to a5 and A to a0, save old s0 at+8 and RA at+12, then JALR a5 at106C2. Other argument registers remain live. No target body/type/ABI or argument-span validity is established.

On normal return,106C4 saves raw R=a0 into s0. If R=0, branch directly to106E2. If R is nonzero, call8202 with a0=0, then call9102 with (a0=address1063C,a1=0,a2=2000,a3=0). Neither return value replaces the saved R. At106E2 restore a0=s0, RA, old s0 and SP, then RET. Thus both local paths return exactly the original indirect result, conditional on saved-register ABI and ordinary returns from8202/9102. There is no BFB4 write in this body, no boolean normalization, and no assumption that the schedule was accepted.

The106D6 AUIPC0/ADDI pair must refer to the real new private1063C symbol after relocation, never retain old PC-dependent−154 in a newly arranged image. The uninitialized parts of the16-byte frame are not initialized by this body.

##107B2..107C0: opaque address wrapper,4instructions/14B

Move original a0 to a1, form1041A in a0 with a real PC pair, and tail106B8. Its direct register flow therefore supplies (F=opaque1041A,A=original a0) to that wrapper. In106B8 the F operand reaches an indirect JALR; that conditional use is confirmed from instructions, but the address carrier's body, code/type/extent/ABI and physical validity remain unknown. No target content or downstream body is read, and no guessed implementation is linked for it.

RA/SP remain untouched in107B2; a2..a7 remain live until the tail. Eventual a0 follows106B8's raw-result contract only if its indirect and subsequent opaque calls return as described.

## Implementation/review obligations and remaining unknowns

Preserve exact bounded original instructions, all fresh load/store widths/order, stack slots/unaltered holes, unsigned comparisons, low32 multiply/low8 store, internal post-RET blocks, and raw a0 contracts. Eight real external4B JAL edges plus eight HI/LO pairs imply24 relocations in the new unit; use the actual declared native API and real emitted schema after source freeze. Shared8202/9102/1049A bodies must resolve by their existing definitions/aliases;105C8 remains honest UND. Opaque1041A gets an address carrier only, without allocated contents or a dummy callee.

These are local control contracts, not vehicle function names or physical effects. ROM0x4004C behavior, all indirect callees,105C8, input memory validity, ABI adherence, physical RAM/ROM/GP/stack/IRQ, V4.1.60 correspondence, final image placement, BLE OTA acceptance and complete replacement versus hybrid design remain unproved. No flashable BIN claim follows.

## Actual independent native results

Both genuine RET-only RED builds compile and produce1252B ET_REL objects, then fail all eight expected body checks. Both GREEN builds compile and link with ld.lld -r --no-relax into3876B SHA3fcb1eca877fc15a9e568e318e6ab5ec4f24966474d3546cac41b474b74afe49, exactly the parent unit. Six exported register-level entries, six UND, eight body boundaries/284B, eight external4B JAL edges, and six I/two S pairs match the original. There is no allocated readonly/writable payload. All96 relocation bytes are constrained by exact opcode/register/rd and target/anchor/addend proofs; all188 other code bytes remain literal, including internal C.J, counter truncation, both indirect JALR operands, fresh reads, raw-result restore and post-RET tails.

The independently compiled23-component platforms exactly match frozen parent artifacts: C86436B SHA4ab13d83cbda7278190640645354e78579145b1ebb82ac7abd343a2b3cd842f6 and C++86556B SHA2762a7da2aed89d7fdad372ad848467f5b728de6c7a8dc2dcbf4f37191816682. They preserve all231 prior physical bodies/247 FUNC names and16 prior strong-hidden aliases literally. New totals are239 physical/256 FUNC names,48 public+17 hidden,118 UND and760 relocations. All413 readonly bytes and82 vector words/62 vector relocations remain unchanged; old IRQ/reset/MEPC code remains literal. Existing callers now resolve the newly defined entries. Increased definitions are not proof of downstream execution or physical effects.

Of22 prior component objects,21 retain their full SHA. RFtimer changes only to expose the existing private20B1049A body by one strong-hidden same-body alias. Independent alias RED/GREEN in both languages preserves all12 old bodies/45 relocations and all data; RED5584B rejects only the missing alias, while GREEN5628B SHAb5660787184edffb05acbae1e75ce524ff2f3bf58c7bc6abbb48bae695097727 proves same section/value/size/body. No new original RF body was read.

Eight finite authored ELF mutations are rejected: lost−4 addend, lost+512 addend, changed S-store rs2, wrong S anchor, missing local8282 call relocation, altered indirect target register, replacing original raw return with zero, and widening byte-counter truncation. These exercise the host ELF checker; they do not run or emulate the original or reconstructed firmware.

The final seal must separately bind actual R53 destination members to their actual copied manifest. All initial static/native producers remain R52 295files/212inputs manifest5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125 through the exact prior-product evidence. Root verification versus actual destination R53 checks must be labeled by the observed phase. Nothing here establishes a final linked image, flashable BIN or OTA acceptance.


