# Outer raw-candidate boundaries, turn 24

Static only. The four PCs from turn23 are **leads**, not an authoritative instruction list: `check.py` independently decodes actual pinned BIN bits at each PC and checks all listed fields exactly. Mapping is file offset = PC − 0x8000; JAL and RV32 C.J/C.JAL immediates are sign-extended and targets wrap modulo 2³². No exhaustive scan or caller/reachability claim is made.

| raw PC | bytes | decoded | rd | displacement | target | source observation and boundary |
|---|---|---|---:|---:|---|---|
| 0x8a48 | efb0e060 | JAL | 1 | +46606 | 0x14056 | `incoming_protocol.c` explicitly annotates `tsl9_incoming_entry_888c` at 0x888c; **conditional** linear walk from that assumed real entry reaches PC in 148 steps (74 compressed, 74 four-byte). |
| 0x13cd2 | 45af | C.J | 0 | +1968 | 0x14482 | `state_events.c` region `tsl9_events_13cc4`, [0x13cc4,0x13cd4), includes PC; **unresolved**. The region begins within the larger original 137c0–13cdc source and is not itself established as a real original function entry. Its represented final four-byte ADDI makes this raw halfword particularly suspect. |
| 0x15248 | 05b4 | C.J | 0 | −1504 | 0x14c68 | `feature_dispatch_handlers.c` region `tsl9_feature_handler_15246`, [0x15246,0x1524a), represents a four-byte branch; **unresolved**, region is not established as a real original function entry. |
| 0x16098 | efe5ef90 | JAL | 11 | −7922 | 0x141a6 | `action_dispatch.c` region `tsl9_record_dispatch_block_1608a`, [0x1608a,0x1609a), represents a four-byte JAL at 0x16096; **unresolved**, region is not established as a real original function entry. |

Region functions are generated architectural blocks, not automatically real original function entries. Even the wider source ranges do not uniquely establish the nearest original function begin for the latter three here; we do not substitute a block start, infer an entry, or attribute provenance to an overlapping raw pattern. The source observations are not independent original disassembly and do not themselves prove instruction boundaries. The conditional walk rejects odd/out-of-range addresses, partial instructions and unsupported >32-bit lengths. Linear length parsing does not prove valid instructions, executable code, control flow, or reachability; branches and embedded data can defeat it. A JAL with rd=11 is not assumed to be an ABI call.

`check.py` pins full SHA-256 of the BIN and each of the four formal source files, checks unique exact source annotations, re-reads and rehashes all inputs afterwards, and suppresses records on any failure. The input hashes are emitted as `pre_sha256` and `post_sha256`. No files under `src/` or earlier experiments are written.

```text
python -B experiments/v4160-opaque-outer-caller-boundaries-turn24/check.py
python -B -O experiments/v4160-opaque-outer-caller-boundaries-turn24/check.py
python -B -m unittest discover -s experiments/v4160-opaque-outer-caller-boundaries-turn24 -v
python -B -O -m unittest discover -s experiments/v4160-opaque-outer-caller-boundaries-turn24 -v
```

Both checker invocations deliberately exit 1 with global `passed: false`, including when `bounded_checks_passed: true`. Tests mutate actual candidate opcode/operand bits in memory, source annotations, and full pre/post inputs; no target execution, hardware, compiler or external disassembler is used.
