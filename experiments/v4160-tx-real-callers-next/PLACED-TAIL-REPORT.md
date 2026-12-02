# Remaining type-17 callers: synthetic placed-link experiment

`placed_tail.py` tests each caller separately against all four hash-pinned **saved** ET_REL aggregates (candidate-aliases C/C++ and unplaced C/C++). The layout is synthetic; this is not aggregate integration, a complete firmware image, device execution, or evidence of flashability.

| Saved caller section | Address | Relocation offset | JAL rd | Linked whole caller bytes |
|---|---:|---:|---:|---|
| `.text.tsl9_callback_flow_block_13598` | `0x13598` | `0x10` | 1 | `de9403d524009306c00450089305000aef50efca` |
| `.text.tsl9_ota_replies_block_9bd6` | `0x9bd6` | `0xa` | 1 | `4e852286d28593062040efe07fe7` |
| `.text.tsl9_ota_replies_block_13ea4` | `0x13ea4` | `0x8` | 0 (tail jump) | `ba863e86c68542856f40bfba` |

For each of the 12 caller/aggregate combinations, the script checks the original and projected type-17 relocation and target ownership, compiles the matching TX and RAM providers, and performs a real `ld.lld --no-undefined --no-relax` placed link. The common validator checks JAL opcode, rd and destination `0x8a56` in both linked caller and original BIN; compares the entire caller and 280-byte TX section to the pinned 76,800-byte BIN (SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`); and checks section-backed TX and NOBITS RAM placement and symbols.

For each combination, missing TX and missing RAM are rejected by the strict linker. Moving the provider to `0x8a58` and changing the relocation addend to `+2` each produce a real linked JAL to `0x8a58`, rejected specifically by the same destination validator. Projection, linker scripts, objects and outputs are created in a temporary directory checked to be outside the repository.

## Reproduction and results

From the repository root, using the indexed Python interpreter:

```text
python -B experiments/v4160-tx-real-callers-next/placed_tail.py
python -OB experiments/v4160-tx-real-callers-next/placed_tail.py
```

Both runs passed all 12 combinations and all four controls per combination; their JSON output was byte-identical. Explicit `require` checks remain active under `-O`. Static independent review found no actionable defects; the reviewer did not independently execute the links.

The caller sections are isolated from saved aggregates, not fresh builds or whole-aggregate substitutions. These results do not establish the remaining non-type-17 edges, runtime behavior, device integration, or flashability.
