# R34 independent context-return and dual-pending IRQ contract

[static-evidence.json](static-evidence.json) freshly compares fixed Runtime raw bytes, r2 and canonical decoding for the complete[8440,848E)35-instruction /78-byte context-return entry and[16D22,16D6E)21-instruction /76-byte IRQ:56 instructions total. Runtime base8000 and SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc are fixed. The user's R33 export-manifest SHA13e8b861de630d2e1f17e6107bef7638885319a1191a0aee801006b0252e905f is unchanged across the static audit. No original execution/emulation, network, hardware, secret range or13E6A body was involved.

## Context-return entry8440

This is not a normal callable C function. It assumes incoming sp already points at a prepared128-byte context frame. It neither allocates that frame nor validates its pointer.

The first operations are exact and ordered:

1. 8440 sets a1=32.
2. 8444 issues **CSRS0x804,a1**, not CSRW. Raw word8045A073 decodes CSRRS x0,0x804,x11. Its set mask is0x20 and the instruction preserves other CSR bits subject to the actual CSR's hardware rules. An invented whole-register write32 would change the contract.
3. 8448 loads a1 from the32-bit word at incoming sp+0.
4. 844A writes that loaded value to mepc.
5. 844E..8486 load29 saved registers in order.
6. 8488 adds128 to sp.
7. 848A executes MRET, ending at848E.

The29 register loads are:

| Registers | Frame offsets, bytes |
| --- | --- |
|ra,tp|4,8|
|t0,t1,t2|12,16,20|
|s0,s1|24,28|
|a0..a7|32,36,40,44,48,52,56,60|
|s2..s11|64,68,72,76,80,84,88,92,96,100|
|t3,t4,t5,t6|104,108,112,116|

The PC word at offset0 is read before ordinary a1 is restored from offset36. Offsets120..127 are not read by this entry. gp is not restored or initialized, and no saved numeric sp is loaded; sp is advanced arithmetically. No CSR state other than the specified804 set operation and mepc write is explicitly prepared here. Effective mepc storage/alignment and MRET behavior remain properties of the actual core.

Original vector slots5 and8 both point at8440. The cached SDK names them Ecall M/U mode, but that is a candidate interpretation, not proof of the physical exception ABI. The creator/owner of this stack frame, earlier exception state, hardware context handling and valid gp/sp remain outside this body.

Its29 register slots match the ordinary LLE save positions studied in R32, but it additionally consumes slot0 as mepc. LLE did not write slot0. Those frames cannot be treated as interchangeable or wired together without separately establishing who creates the PC word and controls exception state.

A simple static counterexample distinguishes the CSR operations: if804 initially contains3, CSRRS with mask32 requests preserved bits plus0x20, whereas CSRW32 requests discarding those3 bits. This illustrates instruction semantics, not a measured physical CSR result or target emulation.

## IRQ16D22

The complete body contains two sequential, independent pending-bit checks and no software stack frame. It uses a4/a5 and ends in MRET. It does not save/restore those registers, establish gp, call another function or insert a null guard.

The first half:

-16D26 performs a32-bit LW from40010414.
-16D2E masks only bit6(0x40);16D32 skips to16D46 if clear.
-If set,16D38 writes the literal32-bit value0x40 to40010414.
-Only after that write,16D3A freshly LBU-loads[gp+360],16D3E ORs1 and16D42 SB-stores the resulting byte to that same slot.

The second half:

-16D4A performs a **fresh**32-bit LW from40010414 after the first half's actual effects.
-16D52 masks only bit7(0x80);16D56 skips to MRET if clear.
-If set,16D5C writes the literal32-bit value0x80 to40010414.
-Only after that write,16D5E freshly LBU-loads[gp+360],16D62 ORs2 and16D66 SB-stores the resulting byte.
-16D6A executes MRET, ending at16D6E. A distinct ordinary function begins there and was not included.

With the original gp20004000, gp+360 is20004168. The body preserves other bits in that byte through read/OR/write and does not clear the software flags. Both pending reads and both conditional byte reads are live. Do not combine them into one initial MMIO snapshot, a combined acknowledgement, or one cached software-flag value.

The writes are literal per-bit values rather than a read/modify/write of pending status. They are consistent with acknowledgement-style register use, but the actual hardware write-one-to-clear behavior is not proven by these instructions alone. The cached SDK's candidate EXTI base40010400/INTFR offset20 and candidate vector39 name EXTI9_5_IRQn support a bounded naming hypothesis; they do not identify a physical MCU, pin, edge source or board function.

Two static scenarios expose invalid simplifications without executing the image:

- An initial pending sample0xC0 followed by a fresh sample0 produces only the bit6 path; caching0xC0 would invent the later bit7 action.
- An initial pending sample0 followed by a fresh sample0x80 takes the second path; returning immediately after the first clear bit would omit it.

Between the first and second byte updates, a changed authoritative byte must be freshly observed when the second path executes. Each store's width and ordering matter independently of those examples.

## Reconstruction and ABI boundaries

A real naked assembly-only C component may reproduce each body without compiler prologues, caller argument assumptions or empty fallbacks. A body-byte match establishes only its emitted instructions.8440 needs an actual upstream context creator and supported CSR/exception-return contract.16D22 needs valid MMIO/RAM mappings and a proven hardware/external context-save mechanism because it visibly clobbers a4/a5.

Neither a generic interrupt attribute nor a guessed PFIC/fast-save configuration is authorized by these bodies. They do not prove hardware acknowledgement semantics, nesting, priorities, interrupt stack ownership, thread scheduling, physical GPIO wiring or a final firmware layout. The unported table references should become references to the actual reconstructed functions while remaining requirements elsewhere stay explicit. No dummy final image or flashable BIN is supplied.

## Independent actual-source, RED/GREEN and binding evidence

The actual target_events.c/.h use assembly-only naked RV32 bodies. Independent source review found no extra frame allocation, whole-CSR replacement, cached pending status, widened software-flag access, null guard or C prologue in the two reviewed entries. The other public RTC entry and private helpers are present in the same compilation unit but their instruction contracts are outside this independent review.

[snapshot-manifest.json](snapshot-manifest.json) records actual native byte copies of the parent's frozen RED and current GREEN C/header into red-input/src and green-input/src. Snapshot/source SHA equality was checked before compilation. The current source SHA is356e075baa4cf36ddc5bf030c07537e9b9101561e3c225119b3ce5fbc1c62f22; header SHA isda5642d9aadb61d68d7cc992dfbb18a71cc072bd3bd2cbdb09917fd27a09ba34.

[red-c.json](red-c.json) and [red-cpp.json](red-cpp.json) record actual compiled RED exit1, rejecting both scoped bodies as four-byte MRET substitutions. Their raw objects are1548 bytes; this scope independently checks2 bodies, not the parent's separate7-body suite. [green-c.json](green-c.json) and [green-cpp.json](green-cpp.json) each confirm2/2 exact matches against the fixed BIN: context78 bytes SHA73aa41f786d162c82daf96fd6db44a01d962d253f50b842aef2b49e5fef290b9 and IRQ76 bytes SHA034c35bc979f6b1385f135ad466d7303c31429d9323484a6290314885ad26f85. Neither reviewed body has a relocation that could later change these bytes.

Both GREEN raw ET_REL compiler objects are1888 bytes, SHA724ab9a00fa9192b8c5e743909f532f9c4c246eb0589bd881229a6000c283cd6. The compilation unit has3 exports,0 undefined symbols,0 writable allocated sections and4 defined JAL relocations belonging to the other local routines. The main verifier's2332-byte artifact is an additional ld.lld -r unit and is distinct from these raw compiler objects. LLVM readelf corroborates symbols and relocations; no function was executed.

[bindings-evidence.json](bindings-evidence.json) independently parses the parent's existing C/C++ five-object platform ELF artifacts,15340/15460 bytes. It confirms11 definitions,9 explicit unresolved requirements and88 relocations, with0 writable allocated sections. Original slots5 and8 both relocate to the same **defined** tsl9_context_restore_irq symbol and section/value. Slot39 relocates to the defined tsl9_exti_5_9_irq; slot57 relocates to the defined tsl9_rtc_alarm_irq. The latter is binding-metadata evidence only. Context/EXTI bytes remain exact in the linked relocatable platform. Remaining undefined functions include the unported CAN/TIM targets plus final layout/entry symbols; no empty fallback or final image resolves them.

The final audit checks receipt sources, copied inputs, compiler artifacts and platform artifact identities. Successful byte/relocation checks establish the described compiled components, while the physical frame creator, CSR/IRQ mechanism, valid memory ownership and actual board mapping remain unresolved.
