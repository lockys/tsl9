# Candidate release: unequal head → next branch

Offline conditional continuation, not an ISA emulator or proof of installed firmware. The original `experiments/tsl9-resident-heap-core/evidence-v1.json` maps RAM to candidate flash by `flash = RAM - 0x20000110 + 0x40380`, conditional on the unproved copy mapping.

| RAM PC | source flash PC | bytes | operation |
|---|---|---|---|
| 0x200001b4 | 0x40424 | b7360020 | lui a3,0x20003 |
| 0x200001b8 | 0x40428 | 83a60619 | lw a3,400(a3) |
| 0x200001bc | 0x4042c | 630ed700 | beq a4,a3,0x200001d8 |

The branch is executed; the machine stops *before* 0x200001d8 (equal) or 0x200001c0 (unequal). In particular, unlike the inherited equal-tail continuation, a newly reached 0x200001d8 is not executed in this invocation. The next load at 0x200001c0, bytes `7623`, is conditionally Xwchc `qk.c.lhu a3,6(a4)`, whereas a standard decoder reports `fld ft6,344(sp)`; neither interpretation is executed here. Earlier Xwchc instructions in the inherited path remain conditional, e.g. `f223` at 0x20000154 is `qk.c.lhu a2,6(a5)` versus standard `fld ft7,280(sp)`. Standard RV32C is not substituted for Xwchc and the physical extension remains unproved.

## State, reachability and faults

At the boundary, `a3` first becomes 0x20003000, then the little-endian word currently at 0x20003190; `a4` and all other registers remain unchanged. One read event occurs, with no writes in this continuation. The true-entry fixtures use head 0x1000, next 0x1008, sentinel 0xffffffff, argument 0x1008, and special pointer 0x1008 or 0x12345678; they reach the unequal head branch and then respectively the taken and fallthrough destinations. The independently written boundary oracle copies all 32 registers, complete memory, trace, and events; its input boundary state is produced by the previous model, so it is not an independent oracle for the inherited prefix. The isolated patched-parent test is explicitly not evidence of entry reachability.

The real-entry fixture makes the special-pointer word the head itself (0x20003190); equality is reached. Its earlier writes do not overlap that word, so this fixture does not establish that an earlier write changes the loaded value or changes the branch. Earlier alias and partial-write behavior is inherited, not reimplemented. Prior bounded exits are left untouched: only PC 0x200001b4 activates this continuation; in particular the pre-existing 0x20000126 return boundary remains an exit. Other earlier branches and faults similarly do not activate it. This is a bounded chain, not a claim that all machine-level paths or repeated list iterations are explored.

A faulting, unmapped, short, or long backend read at 0x200001b8 leaves PC there, commits the prior LUI and its trace, and does not commit the load, branch, or a register change from the read. The normal inherited `CheckedMemory` rejects wrong read widths and types. The fixed effective address is aligned, so an unaligned load cannot arise in this continuation. Backend side effects on a failed read are backend-defined; synthetic tests check their recorded read event and unchanged memory. Full candidate bytes are pinned by the inherited identity check; tests flip one bit in each byte even with the digest patched, not every possible bit mutation. A separate test bypasses the parent validation to check each byte of this stage's instruction ledger; explicit expected operations test its decode table.

Verification from this directory: `python -m unittest test_heap_release_next_branch` and `python -O -m unittest test_heap_release_next_branch` (seven tests each). No device, network, target execution or firmware modification during model construction. Candidate mapping, installed identity, hardware behavior and Xwchc profile remain unproved.
