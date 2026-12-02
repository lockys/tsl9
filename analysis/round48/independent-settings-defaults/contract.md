# R48 independent settings defaults and writers

## Evidence and scope

Fixed server Runtime V4.1.00, base 0x8000, whole-file SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. This is not proof of screenshot V4.1.60 or physical firmware. Canonical SHA256 82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. Independently fresh radare2 plus bounded raw reads match all 12 complete functions 12C5E..12FDC: 302 instructions, 894 bytes. Loader 12FDC..13124 is peer-only metadata (93 instructions/328 bytes); this review makes no loader semantic claim. static-evidence.json retains exact instructions, ranges, raw bytes, fresh commands, guards and initial R47 product identities.

Only whole-file streaming digests and bounded code-range reads are used. Protected 1A334 is an address/length reference only: no content read, output, retained bytes, allocation, or standalone content digest. Excluded identity/secret/callback bodies are not reviewed. No original or rebuilt target execution, emulation, network or hardware occurred.

## Six page writers

Each begins with fresh LW ROM-table pointer [0x4004C], then a 272-byte frame, RA at sp+268. The opaque copy-shaped call gets a0=sp, a1=referenced RAM, a2=raw length. After normal return it calls 9B6C with a0=Flash address, a1=sp. There is no frame zeroing and no check of either return value. Restore RA/frame and RET follow.

| Entry | RAM reference | Raw copy length | Flash destination |
|---|---|---:|---|
|12C5E|2000C490|256|08077900|
|12D06|2000C308|256|08077800|
|12D68|2000C590|256|08077700|
|12E72|2000C690|256|08077600|
|12EF6|2000C408|133|08077500|
|12F58|2000C298|112|08077A00|

Conditionally on the opaque copy completing its requested contract, the four 256-byte copies supply sp[0..255]. A 133-byte copy supplies sp[0..132] but leaves 123 consumed bytes sp[133..255] untouched; the word at 132 has three bytes not initialized here. The 112-byte copy leaves 144 consumed bytes (36 words) sp[112..255] untouched. sp[256..267] is a gap; saved RA is sp[268..271]. No source/buffer span check appears. These are observed limitations, not tails silently repaired by the reconstruction.

Shared page 9B6C..9BAC is freshly checked separately (23 instructions/64 bytes), not added to the 302/894 scope. Existing sealed R39 contract describes 18C46's 64 live LW source reads at offsets 0..252, total 256 bytes, aligned destination, and unbounded fresh status polls. See ../..//thirty-ninth-round/independent-storage/contract.md and its guard in static evidence. No new downstream original-body inspection was made.

9B6C frame32 saves s0+24,s1+20,RA+28 and source pointer+12. It clears CSR800 mask0x88, calls 18BEC, calls 18BE4(a0=49), calls 18C18(raw destination), fresh-reloads source+12, calls 18C46(raw destination,source), calls 18C0A, sets CSR800 mask0x88, restores frame and returns. Clear/set is not save/restore. No timeout, status test, rollback or Flash-success predicate is established. On normal return a0 is the aligned destination inherited from the existing callee contract, not a proved success code.

## Defaults and preserved bits

Default frames are 16 bytes, with s0+8/RA+12; 12F8A additionally saves s1+4. Each freshly reads [0x40048] and requests a clear-shaped operation of 256,256,256,256,133,112 bytes respectively. No result test proves the clear succeeded. Each eventually restores its frame and uses a 4-byte JAL rd0 tail to its corresponding writer.

12C90/C490: after clear, SB90 at +255, SW0=0B431402, SW4=0D450C44, SW8=2B0C2C0A, SW12=0510460E, SW16=501E0711, SW20=1E205F1F, SH24=2A21.
12D38/C308: clear256, SB90+255, then writer tail.
12F28/C408: clear133, SB90+132, then writer tail.

12D9A/C590: SB90+255; ordered word writes below preserve bits from fresh post-call RAM loads:

| Offset | Stored value |
|---:|---|
|0|(fresh W0 & 00000200) OR FF000000|
|4|99800300|
|8|(fresh W8 & 00000002) OR 0000FF04|
|12|(fresh W12 & 02000000) OR 049AA023|
|16|030000FF|
|20|(fresh W20 & 00020000) OR FF089B00|
|24|A0230000|
|28|(fresh W28 & 00000200) OR 00FF089C|
|32|9F000300|
|36|(fresh W36 & 00000002) OR FF00FF0C|
|40|(fresh W40 & 02000000) OR 0C9E9803|
|44|03FF00FF|

Exact read/store order is retained by the literal-byte proof: LW12 precedes SW8, LW20 precedes SW16; LW40 is followed by SB0 at byte48 before SW40. Folding these masks to constants merely because a clear was requested is unjustified without proving opaque ROM completion and absence of intervening changes.

12EA4/C690: clear256, SB90+255, fresh W0 &00000200 OR00FF0800 then SW0, SH4=60FF, SB6=20.
12F8A/C298: clear112, SW0=0FFF0000, SW4=1, SW8=257. Then fresh LW RAM[gp+84] at12FBE, fresh ROM pointer [4004C] at12FC0, a2=4, a1=address1A334, a0=that freshly loaded pointer+12, invoke12FCE. This does not prove destination equals C298+12. The protected four-byte content stays unknown and unmaterialized.

## Native relocation contract and boundaries

Own scope has 13 genuine HI20/LO12_I pairs (12 RAM and one protected address) and 12 four-byte JAL edges: six rd1 page calls, six rd0 writer tails. Pair targets and addends must be checked symbolically, with each LO referencing its actual AUIPC anchor. Normalization masks only 152 relocation bytes; 742 literal bytes, including all ROM/RAM loads, masks, widths, stack operations, store order and branches, must match. No broad PC masking, RELAX relocation, synthetic allocation, fake ROM implementation or linked firmware is accepted.

Seven external data symbols remain undefined, including the protected constant. The shared page is one strong hidden alias of the existing 64-byte implementation, not a duplicate body. Original absolute RAM/Flash meanings, physical ROM ABI, linker layout, device compatibility, update transport, and successful hardware programming remain unconfirmed. C naked assembly crosscompilation establishes relocatable instruction reproduction only.

