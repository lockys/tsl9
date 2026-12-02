# Bounded outer → FA7C offline handoff

Run from the repository root:

```
python -B experiments/v4160-outer-fa7c-handoff-next/test.py
python -B -O experiments/v4160-outer-fa7c-handoff-next/test.py
```

Both passed here: three fixed expected scenarios and one detected valid opcode mutation, with explicit checks active under `-O`. The full original firmware image is checked against SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; the existing FA7C byte ledger is checked before execution. The negative control changes the mode-1 `ori` immediate from 2 to 6 in a private code copy and must disagree with the fixed expected results.

The existing outer oracle executes from its normal entry with a synthetic 8202 zero return and synthetic 82a8 record copy. Its entry snapshot is replayed with explicitly initialized `gp+285` and `gp+286`. An observer captures RAM immediately before the call instruction at `0xc84e`, then captures registers immediately after that instruction transfers to `0xfa7c`; this handoff relies on the interpreted call instruction not writing RAM. The test checks the actual destination, link `0xc852`, GP and record pointer, and all twelve copied bytes. The existing FA7C decoder is then invoked on a relocated contiguous byte array containing the mapped snapshot bytes in `[GP, SP)`. The relocation preserves address differences. The resulting mapped bytes are compared with independently fixed expected RAM, including the three mapped GP state bytes and the complete record; mapped bytes outside that range are carried forward unchanged, not exercised by the decoder. The check detects net changes to previously unmapped bytes in the relocated range, not reads, same-value writes, or writes later reversed. The three mode-1 scenarios cover changed bit, nonboolean current, and unchanged bit with unequal current; each reaches the tail edge.

This is a bounded composition, not continuous CPU execution: the FA7C decoder starts its own register state and reports only return versus tail; outer execution is not resumed, and `0x12a08` is never executed. The memory array is an adapter, not an MMU or fault model; unchanged unmapped-byte checks cannot detect reads or same-value writes to those bytes. Only the fixed disjoint GP and stack addresses produced by this outer oracle are exercised; no alias behavior is claimed, and other outer paths, modes and returns are not covered. Synthetic providers and inputs do not establish firmware reachability, real ABI/provider behavior, hardware effects, or an outer return. The two interpreters and fixed semantic examples are bounded evidence, not independent CPU execution or proof of decoder correctness.
