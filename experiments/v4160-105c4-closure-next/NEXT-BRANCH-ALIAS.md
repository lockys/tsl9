# Next branch: artificial backend write alias

This is an **offline synthetic entry-chain** experiment, not a claim of physical reachability, installed firmware, device behavior, or hardware/MMIO alias semantics. It starts at the model's entry and uses one shared byte map, but deliberately adds a backend side effect: the halfword store to `0x200031a2` also copies its two bytes to `0x20003190`. These addresses do not overlap naturally. The alias is an artificial mapping; the test does not establish that any real backend implements it. The inherited prefix and its conditional instruction interpretation remain model assumptions.

With identical initial state, head `0x1000`, head-next/branch comparison target `a4 = 0x1008`, and initial word `0x20003190 = 0x00001008`, the predecessor's accounting store writes `0x0001`. Without the artificial alias the final load is `0x00001008` and BEQ takes `0x200001d8`; with it the shared word becomes `0x00000001` and BEQ falls through to `0x200001c0`. The test independently specifies all 32 registers, the complete byte map, instruction trace, memory-call events and destination for both runs. The extra side effect is not reported as another CPU memory call; its effect is checked in the complete byte map. The fixed comparison target and before/after word are checked explicitly.

Final-load exception, short, long and unmapped cases verify the committed preceding alias write, complete state, LUI, fault PC and attempted read. Sensitivity checks suppress the alias or forge the final read and require the full-state comparison to reject each; a changed instruction byte is rejected both normally and with predecessor validation bypassed. These are synthetic perturbations, not exhaustive mutation coverage.

Run from this directory, with Python 3:

```text
python -m unittest test_heap_release_next_alias
python -O -m unittest test_heap_release_next_alias
```

Both passed (3 tests each). No device connection, binary modification, or commit was performed.
