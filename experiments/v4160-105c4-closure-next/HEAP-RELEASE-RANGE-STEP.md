# Candidate release range step (offline)

This extends `heap_release_loop_step.py` from its reachable stop at `0x20000148`. It executes one second unsigned comparison; if taken it executes the existing `0x1de` moves and jump, stopping **before** `0x2000013c`. Otherwise it executes the addition and unsigned comparison, stopping **before** either `0x200001d8` or `0x20000154`. Earlier exits retain the preceding model's boundaries. No iteration beyond those boundaries is modeled.

| RAM PC | Original bytes | Decoded operation |
|---|---|---|
| 20000148 | 63 eb a8 08 | bltu x17,x10,200001de |
| 2000014c | 13 87 87 00 | addi x14,x15,8 |
| 20000150 | 63 64 e5 08 | bltu x10,x14,200001d8 |
| 200001de | be 86 | mv x13,x15 |
| 200001e0 | c6 87 | mv x15,x17 |
| 200001e2 | a9 bf | j 2000013c |

The inherited ledgers cover earlier instructions and boundary bytes. The three new words are independently pinned and decoded, including register operands and branch targets; validation requires the inherited immutable, digest-checked image. The addition wraps modulo 2^32, comparisons are unsigned, and equality does not take BLTU. No memory access occurs in the added instructions. Existing synthetic mapped-memory, alignment, read-width and committed-before-fault rules remain in force; no assertion is made about physical fault/MMIO behavior.

The tests compare the full 32-register state, PC, committed trace, complete synthetic memory events and final map for success and load faults, including equality, signed-boundary ordering, wrap, both branch directions, byte mutations with digest adjusted, and actual entry-to-boundary chains. Run from this directory:

```
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_heap_release_range_step
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_heap_release_range_step
```

Evidence is the candidate reference image and `experiments/tsl9-resident-heap-core/evidence-v1.json`; conditional copy mapping is not proof of the installed ROM, boot, actual ISA profile, device execution, or full allocator semantics. No device is contacted.
