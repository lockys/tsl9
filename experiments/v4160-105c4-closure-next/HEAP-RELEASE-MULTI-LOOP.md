# Candidate release traversal: bounded local model

Offline V1.31 candidate only. `heap_release_multi_loop.py` starts at synthetic PC `0x2000013c`, not at the function entry: caller supplies all 32 RV32 registers and a synthetic memory implementation. This does not establish reachability from entry, installed ROM identity, physical memory behavior, or target execution. The carrier and release digest are checked by the existing entry validator; the seven local instruction byte pins are separately fixed and checked, not borrowed from mutable predecessor ledgers. Evidence: `experiments/tsl9-resident-heap-core/evidence-v1.json`, selected release operations.

Each budget unit retires one instruction; zero is allowed. Exhaustion stops before the next instruction with `reason='budget'`, and execution can be resumed with another budget. No claim of nontermination follows from exhaustion. The exact exits are `0x200001d8` (`bounds`) and `0x2000014c` (`non-loop`), before either instruction executes. The second loop branch at `0x20000148` is executed; no later release logic is modeled. On fault the exception propagates, PC stays at the failing instruction and only previously retired instructions appear in trace. Unaligned reads do not call memory; read faults and wrong-width results leave the destination register unchanged. The memory object supplies events, aliasing and fault behavior; this local slice never writes memory. Register values and comparisons are unsigned RV32; word reads are little-endian and checked for alignment and width.

The modeled operations are standard RV32I/C in the evidence, not conditional Xwchc instructions. Later conditional Xwchc operations are outside this model; no physical ISA profile is established. Tests use independent literal expected traces/events/registers, multi-node and cyclic inputs, boundary and wraparound addresses, aliases, fault cases, and rehashed mutations of each local pin. They do not use Python `assert`, so run identically under optimization:

```
cd experiments/v4160-105c4-closure-next
python -m unittest test_heap_release_multi_loop
python -O -m unittest test_heap_release_multi_loop
```
