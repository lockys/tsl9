# R32 independent IRQ contract

[static-evidence.json](static-evidence.json) records a fresh offline raw-BIN/r2 audit of LLE[8490,8516),64 instructions /134 bytes, and BB[18492,1849E),4 instructions /12 bytes. An additional39 instructions establish a bounded initialization lineage: init922E..926E(19),8E82..8EAA prefix(15),19736..19744 seed(5). The total reviewed instruction count is107. The fixed Runtime SHA is32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc, base8000. Original execution/emulation, network, hardware, secret ranges and dispatch13E6A are excluded.

## Canonical resynchronization

The canonical linear list has no instruction at8490. Its848E entry is an illegal4-byte decode of00001971 and consumes the first two bytes of the actual requested entry. Fresh decoding from8490 interprets1971 as compressed ADDI16SP with immediate-128. All following63 LLE instructions agree with the canonical list, and all134 bytes agree directly with the immutable BIN. The canonical artifact is preserved unchanged; this review records a local resynchronization rather than editing it.

## LLE software frame and call boundary

The first instruction subtracts128 from incoming sp. This is the sole frame allocation; it preserves incoming16-byte alignment if that alignment was already valid. No stack switch, gp initialization, nesting policy or CSR context save occurs in this body.

The29 four-byte saves occur in exactly this order at offsets4..116, followed by matching loads in exactly the same order:

| Register set | sp offsets |
| --- | --- |
| ra, tp |4,8|
| t0,t1,t2 |12,16,20|
| s0,s1 |24,28|
| a0..a7 |32,36,40,44,48,52,56,60|
| s2..s11 |64,68,72,76,80,84,88,92,96,100|
| t3,t4,t5,t6 |104,108,112,116|

Slots[0,4) and[120,128) are not written by this wrapper. The instruction sequence does not save gp or incoming sp as data. It restores sp by adding128 after the callee returns. Thus callee stack discipline and gp preservation remain necessary contracts; the handler does not repair an arbitrary invalid gp/sp.

After the saves:

- 84CC computes a1=gp+384.
- 84D0 loads a0 as a32-bit function pointer from[a1].
- 84D2 performs a32-bit JALR through a0, linking ra to84D6.
- All29 saved registers are reloaded, sp increases128 at8510, and8512 executes MRET.

The function pointer is freshly loaded on each entry. With gp20004000, its slot is20004180. At the call boundary a0 contains the loaded target and a1 contains the slot address; this is observed register preparation, not an established C callback prototype. Other argument registers retain their incoming values until the callee changes them. Do not invent a pointer-null check, early return, wrapper status or new callback arguments. The original will attempt the indirect call even when a hypothetical slot is zero or invalid; this observation is not permission to execute it.

## GP384 initialization lineage

At9246, the visible init922E path calls8E82. That prefix performs an earlier opaque indirect ROM call at8EA4; if it returns,8EA6 calls19736. The19736 prefix then:

1. LUI a5,20000 establishes20000000.
2. 1973A loads[a5+8], i.e. RAM[20000008], into a5.
3. 1973C allocates96 local stack bytes and1973E saves s0.
4. 19740 stores the captured pointer to[gp+384].

This proves the static source of the pointer store and its direct call lineage, conditional on earlier calls returning. It does not show actual startup execution, the value at RAM[20000008], who created that value, whether it is executable/valid, or whether later code modifies the slot. No low-RAM contents were read from hardware or fabricated from the BIN.

## BB direct low-RAM pointer call

The entire12-byte body is:

1. 18492:LUI a5,20000.
2. 18496:LW a5,4(a5), loading RAM[20000004].
3. 18498:compressed JALR through a5.
4. 1849A:MRET.

The raw compressed halfword is9782: quadrant2, funct4=1001, rs1=x15, rs2=0. Its architectural expansion is JALR x1,0(x15), so it links ra to1849A. The r2 ESIL reported for this instruction incorrectly describes its link-register effect; this review uses the raw encoding and opcode rather than treating that ESIL as an execution oracle. LLE's raw JALR word000500E7 independently confirms rd=x1/rs1=x10/imm0.

BB has no software frame, saves, restores or null guard. It visibly overwrites a5 and ra. MRET alone does not establish restoration of general-purpose registers on a generic RISC-V core. A hardware fast-save mechanism or an earlier dispatcher may supply context handling, but neither is proven by these four instructions. A naked C assembly component reproducing these bytes must not be marketed as a complete generic IRQ ABI.

## Hardware and reconstruction limits

Neither body reads/writes mepc, mstatus, mcause or a software interrupt-stack CSR. R31's observed vendor-CSR writes0xBC0=31,0x804=3 and mtvec mode3 are separate startup facts. They do not establish the physical PFIC/fast-save/nesting behavior, exact saved hardware register set, vector indexing, interrupt acknowledgement policy, priority or stack ownership. No MCU-specific interrupt attribute or extra context-save policy is inferred here.

A direct byte match for authored RV32 naked C functions can establish the emitted instruction body, including compressed-versus32-bit JALR width. It cannot establish that the final vector table points at them, that incoming gp/sp are valid, that resident-ROM pointer slots are initialized, or that hardware interrupt entry/return and nesting behave correctly. The required external pointers and callback/IRQ ABI remain unproved until separately evidenced. No linked executable firmware, dummy handler, hardware run or flashable BIN is part of this review.

## Actual reconstructed source and object audit

The actual target_irq.c/.h implement basic assembly-only naked RV32 entries with explicit RVC selection and no RELAX. Only LLE's indirect call is enclosed in a NORVC region, preserving the original4-byte JALR. No generic compiler interrupt attribute, C prologue, pointer check or frame-hole store was added. The independent review found no body mismatch.

[native-evidence.json](native-evidence.json) independently compiles that actual source in C11 and C++17 with Clang18, RV32IMAC/Zicsr/ILP32. Both raw ET_REL objects are1128 bytes, SHA f9e3ce22333fa8dbb5feba30a2e3bcedacdeea75e8251fd5972ad3f101ce7d0a. Each has2 exports,0 undefined symbols,0 relocations and0 writable allocated sections. ELF parsing and llvm-readelf corroborate the function symbols and sizes. The emitted12/134-byte sections match every byte of the corresponding fixed BIN ranges:

- BB SHA f7a24c86bf0be9fc86c0c96ee6947f62ee99e3e99f8f703419047c350557611e.
- LLE SHA d4cd66dcce6f24ad8ca4dc75e882cb851321268c465e2b644de42e3cd95f7f2a.

The main verifier's1256-byte unit is additionally linked with ld.lld -r and is a different artifact from this raw1128-byte compiler output. Allocated code is146 bytes; object-file metadata length is not target RAM consumption. Actual source SHA256 is e9b33dfa8c41fbca57461dc7a09a047621b73fee314e110beadf040a5365a173 and header SHA256 is7e49742ee7d58fda2b7c9b38016b0c381215ab1e669c973a8041e494fc304d0c. Neither authored IRQ function was executed. All pointer/hardware ABI limits above remain in force despite the exact byte match.
