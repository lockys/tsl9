# 0x8a96 bounded static ledger

`ledger.py` independently decodes the original flat BIN (file offset = PC − 0x8000), not a compiled artifact. Its manual expected records cover the prior branch at 0x8a76 and the contiguous entry at 0x8a96 through the first control transfer at 0x8a9a, inclusive. The prior `bne a4,a0` targets 0x8a96; `lhu a5,154(gp)` reads two bytes; `bne a5,s2` targets 0x8abe when unequal. Fall-through is 0x8a9e. 0x8a96 is the **bounded entry**, not proof of an active runtime entry or reachability.

The gp-relative address, stack aliases, runtime register values, and whether either path executes are unknown. The formal source names the latter relocation `tsl9_transport_reject_8abe`, but the linked address of that formal label is unknown: no link or compiler is used. Source fragments are checked alongside full-file SHA-256 pins, not treated as proof of binary equivalence. The bounded analysis makes no claims beyond this first transfer.

The CLI hashes the entire BIN and formal source both before and after analysis, always prints JSON with global `passed: false` and exits 1; `bounded_passed` only describes these static checks. Any pin, source, decode, argument, or post-check failure makes it false. Tests include each actual instruction bit's independently specified semantic effect, source mutations, signed immediate and truncation boundaries, and independent pre/post pin failures.

From this directory, using the indexed Python interpreter:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -m unittest -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O -m unittest -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe ledger.py
```
