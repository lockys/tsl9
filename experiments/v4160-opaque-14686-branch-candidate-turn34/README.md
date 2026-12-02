# 0x14686 fallthrough candidate

`candidate.c` is a handwritten ISO C candidate for **only** [0x14686,0x14696), conditional on reaching this fallthrough and successful byte reads. Its stack pointer is explicit and its returned values are the only modified registers, x14 and x15. Taken branch and join instructions are excluded. There are no memory writes. The stack must supply at least 46 accessible bytes from entry sp; byte access has no stronger alignment requirement. It reads sp+45 before sp+44 and forms the little-endian value explicitly, masking to 10 bits. An 8-bit C byte (`CHAR_BIT == 8`) is a strict precondition; `candidate.c` rejects other byte widths at preprocessing. Memory must be ordinary stable memory, not volatile or concurrently modified. The prior external slot can modify memory; no input values are assumed.

The five decoded instructions yield x14 = zero-extend byte[sp+44] and x15 = ((zero-extend byte[sp+45] << 8) | zero-extend byte[sp+44]) & 1023. This is a derivation, not a proof of C equivalence, execution, reachability, valid addresses, fault behavior, or any global firmware property. As in turn28, the earlier branch outcome is unknown. Other registers are unchanged by this segment.

`check.py` independently reads the raw BIN (base 0x8000), full formal source annotation, and local C candidate, verifies their SHA-256 pins before and after, and statically decodes the five literal expected instructions and exact end boundary. It also checks the exact leading lexical CHAR_BIT guard in the candidate; this is not a C equivalence test. The source annotation is pinned independently, not decoded. No other experiment scripts are imported. Failure suppresses decoded output. `passed` is always false and the CLI exits 1; `bounded_passed` only describes the bounded static check. Tests modify copies of the actual inputs and instruction bytes, and check post-read failure and both CLI modes. No C compilation, execution, target execution or ISA simulation is performed.

Run:

```
python -m unittest discover -s experiments/v4160-opaque-14686-branch-candidate-turn34 -v
python -O -m unittest discover -s experiments/v4160-opaque-14686-branch-candidate-turn34 -v
```
