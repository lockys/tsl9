# Candidate V1.31 release nonzero prefix

This offline, bounded model reuses `heap_release_entry.Machine` and its 212-byte heap identity check; obtain the heap through `entry.checked_heap` to additionally verify carrier, copy mapping and evidence. The ledger independently fixes the entry instructions and the nonzero bytes including the next branch, so changing a ledger byte and recomputing the digest is rejected. It does not authenticate arbitrary changes if the trusted digest constant itself is replaced.

After the entry prefix, nonzero `a0` takes `c.bnez` at `0x20000120` to `0x20000128`. The model executes `lui a5,0x20003`, loads `t3` from `0x20003194`, repeats the LUI, loads `t1` from `0x2000318c`, clears `a3` and copies `t3` to `a5`. It stops at `0x2000013c`, before the `bleu` instruction. Zero input is rejected at the branch after the common prefix has committed, rather than modelling the null path.

Memory is explicitly mapped synthetic memory, including the port-shaped address; there is no MMIO, native execution or device access. Reads and writes occur in instruction order and may alias through the supplied memory implementation. A failing access leaves PC at that instruction, does not append it to the committed instruction trace, and preserves previous effects. The supplied `bridge.Memory` makes word operations atomic. The machine object remains available after an exception. The entry's fence is an instruction trace event, not a memory operation.

The mapping is conditional evidence, not proof of installed firmware, hardware behavior, or boot. No instructions after the boundary are modelled.

From this directory run:

```
python -B -m unittest test_heap_release_nonzero_prefix
python -B -O -m unittest test_heap_release_nonzero_prefix
```
