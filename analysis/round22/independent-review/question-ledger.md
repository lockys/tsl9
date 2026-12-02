# Independent R22 expectations and direct-byte observations

This ledger was written before reading R22 candidate findings. The parent supplied the seed addresses and G1–G6 requirements; this is an independent semantic review, not an independent discovery claim. `audit.py` reopens the immutable runtime read only and checks exact bounded r2 decoding against raw bytes and the canonical linear disassembly. `fresh-bounds.json` records the current pass. No original firmware execution, emulation, network, hardware or external processing occurred.

The following facts are independently confirmed static instruction observations. They do not by themselves close the whole DND feature.

| Question | Direct-byte fact and implication | What remains required for complete feature analysis |
|---|---|---|
| Q01 Event argument semantics | `EA36..EB32` passes event in a0, count in a1 and phase in a2 to E0AA. Sites EA98/EAD0/EB08/EB28 carry phases 0/2/3/4; EB18 joins the EB02 tail with phase 1. Matching the phase call alone does not prove the event handlers. | Explain each reachable event/count/phase handler in E0AA, all mode dispatch tables, and state mutations/callees that can affect DND. |
| Q02 AC72 event | AC7A skips unchanged inputs. AC82 stores a0 to RAM `2000BEE0`. AC86+AC8C computes `80 + (a0 == 0)`; AC92 therefore sends event 81 for zero, event 80 for nonzero to 1651A. | Bind AC72 callers and their meaning; account for all matching records and downstream actions. |
| Q03 Core state/config | Startup 183FE/18402 gives gp=`20004000`. 17056 writes DND state at `2000416C`; 1719A stores task id at `2000416D`. Config pointer slot is `20004054`, and config accesses dereference the pointer before offsets 3,4,6,7,8. | Trace relevant config object initialization, replacement, copy and generic setting writers; adjacent pointer-slot bytes are not config object bytes. |
| Q04 Config bulk copy | 14138..14148 calls external slot `4004C` as `(a0=*s1, a1=s0+24, a2=16)`. 1414A..1415A repeats `(a0=*s1+96, a1=s0+59, a2=16)`. The external function identity is an ABI inference from the arguments and context. | Identify the enclosing dispatch selector, length checks, object identity, pre-copy side effects, post-copy persistence/reporting and all DND bytes in the 16-byte source. |
| Q05 B0 serialization | 135D4 first reads a busy byte and may return at1395E. It zeros a 33-byte stack record and packs several getter results; first getter10280 is masked to9bits. | Full builder through send/return, exact DND field, each getter's source, post-read packed masks, transport and retry behavior. A builder-prefix witness is not full serialization proof. |
| Q06 Pending/cancel/report | 1730E refuses nonzero busy/length byte `2000C7A5` before mutation. It writes retry50 at `2000C7A4`, encoded length at +A5, payload header+data at +A6 onward and completion callback pointer at `2000C7A0`. 171C2 cancels task bit2, clears +A4/+A5 and clears callback pointer before calling it. 17216 decrements retry modulo256; zero invokes completion with a0=1, nonzero rearms task event1 with interval2. 172C2..1730C compares acknowledgment event/bytes then completes with a0=0. | Connect this shared report channel to DND B0 reports and other writers; separately close all pending CAN selectors and B5BA/BC1A consumers and explain replacement/cancellation. |
| Q07 Dynamic callback | 17372 stores caller a5 at `2000C7A0`; 171F4 loads it,17206 clears it,1720C tailcalls it with completion status. Full canonical scan finds direct calls to1730E at17498/17514. Their preceding AUIPC/ADDI pairs both provide callback1743A. 1743A rearms event1, and on success with gp+378 clear schedules17474 and sets gp+378. | Direct-call and raw-literal scans are bounded evidence, not a proof no computed indirect entrance exists. Audit other callback families/registrations independently. A RAM callback pointer cannot be classified external merely because invocation uses jalr/jr. |
| Q08 Tables | 1651A scans 127 event/action pairs at pointer `*(gp+96)` (offset0..252 step2), then two separate 7-byte record arrays at `*(gp+100)` and `*(gp+104)`, indices1..35. It forms9bit event numbers from record[0]+bit0(record[1]) and dispatches1775E only when bit1(record[1]) is set. There is no early exit after a match. | Bind pointer writers/defaults/runtime config mutators, distinguish fixed BIN tables from mutable RAM data, and close15378/1775E actions. Zero defaults do not prove tables remain zero. |
| Q09 Dependency closure | The core contains direct BIN calls and indirect external API table calls. Verified core body boundaries do not establish the transitive semantics of A212,16F4A,9770,9102,1049A,8294,AB12,13B5C or further descendants. External API pointer loads are from40000+ offsets outside this runtime image, whose backed extent is8000..1AC00. | A per-edge semantic explanation or justified scope exclusion is required. Dynamic RAM pointers and unresolved BIN code are separate from genuine out-of-image API/MMIO leaves. |
| Q10 End-to-end feature | Core task reads config[8]&15; a special config[3]&15==15 plus8294()==1 caps argument at3, then calls A212. Bit2 task conditionally disables DND via config[4]&16/AB12; bit4 requests report13B5C. Entry17048 disables by clearing state/canceling task events/scheduling report and1049A(0); enable uses config[7]&7 times960000 to arm event2 if nonzero. | G1–G6 may only close when setting→core scheduling→all applicable producers→consumers→transport/report/cancel interactions are described without unresolved in-BIN semantic gaps. Delivery also must be independently byte/hash checked. |

G1 remains pending source/feature binding review; G2 is independently byte-corroborated for the core spans but its relevant dependencies remain pending review; G3/G4/G5/G6 remain pending candidate comparison and reconciliation. No requirement is closed solely by the above byte checks.

## Selected exact assembly witnesses

```text
0x17056 23868116 sb s0, 364(gp)
0x17090 03c5d116 lbu a0, 365(gp)
0x17128 ef30af8e jal ra, 0xa212
0x1719a a386a116 sb a0, 365(gp)
0x17314 03465649 lbu a2, 1173(a2)    ; busy/length at2000C7A5
0x17318 45e2     bnez a2, 0x173b8
0x17372 2329f742 sw a5, 1074(a4)     ; callback at2000C7A0
0x171f4 03a34700 lw t1, 4(a5)
0x17206 23af0758 sw zero, 1438(a5)   ; callback cleared before call
0x1720c 0283     jr t1
0x17484 97070000 auipc a5, 0x0
0x17488 938767fb addi a5, a5, -74    ; callback1743A
0x17500 97070000 auipc a5, 0x0
0x17504 9387a7f3 addi a5, a5, -198   ; callback1743A
0xac82  2381a726 sb a0, 610(a5)      ; RAM2000BEE0
0xac86  13351500 seqz a0, a0
0xac8c  13050505 addi a0, a0, 80
0xac92  efb09008 jal ra, 0x1651a
```

The full exact selected assembly is reproducible with `audit.py --assembly`; its stdout is not a claim of original source recovery or runtime execution.
