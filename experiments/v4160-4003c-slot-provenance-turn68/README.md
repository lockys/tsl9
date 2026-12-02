# 0x4003c slot: bounded static provenance (turn 68)

Prior evidence searched first: `experiments/v4160-1a638-bounded-consumer-turn67/`, `experiments/tsl9-sequence-pattern-data/`, and `experiments/tsl9-wch-memcmp-contract/`. The prior consumer ledger supplies the other instructions and conditional argument arithmetic; this independent field decoder specifically checks the address materializations, load and actual compressed call. No previous artifact is imported or modified.

The pinned input is `experiments/v4160-six-leaf-aggregate/run-01/reference.bin`, size 76,800, mapped here at `0x8000`, hence image interval `[0x8000,0x1ac00)`. The four-byte slot `[0x4003c,0x40040)` lies outside that interval. Consequently its installed contents are not in this BIN; its origin, writability, runtime value, target, semantics and reachability are unknown. A WCH comparison routine is only an unproven candidate, not evidence of the installed target.

Raw little-endian instruction fields, checked against the actual BIN:

| PC | bytes | fields / consequence |
|---|---|---|
| 12036 | `178c0000` | AUIPC x24, 0x8000; PC-relative base 0x1a036 |
| 1203a | `130c2c60` | ADDI x24,x24,1538; result 0x1a638 |
| 12040 | `370d0400` | LUI x26,0x40000 |
| 12056 | `8327cd03` | LW x15,60(x26), effective address 0x4003c |
| 1205e | `8297` | C.JALR x15: implicit link x1, return PC 0x12060; target is loaded value with bit 0 cleared |

The caller at `0x12046..0x12060`, per the prior bounded consumer decode, prepares a0=s3, a2=6, and a1=`0x1a638+6*(2*channel+state)` before the indirect call; `0x12060` tests its result. This is an argument preparation, not proof that the unknown callee reads six bytes, returns, or implements comparison. State and register stability and runtime control flow remain conditional.

## Writer search and limitations

The proof searches the entire mapped BIN at every halfword offset for **immediately adjacent** 32-bit `LUI rd,imm20; SW rs2,imm12(rd)` where rd is nonzero and the computed address is exactly 0x4003c. It finds **zero raw matches**. This is a raw encoding pattern scan, not a disassembly, CFG, reachability or exhaustive writer search; scanning data and misaligned instruction starts can produce false positives. It misses separated instructions, other register construction, compressed stores, byte/halfword writes, aliases, indirect pointers, startup copies, external code, DMA and hardware writes. Zero matches proves only absence of this exact byte pattern under the stated mapping, not absence of a writer.

## Reproduction and boundaries

Use indexed `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` with `-I -B` or `-I -OB` on `proof.py` and `test_proof.py`. The pre-import guard requires isolated mode and disabled bytecode before non-built-in imports. The proof hashes and sizes the full reference BIN and `experiments/tsl9-v4160-startup/src/conditional_runtime_native.c` both before and after analysis; snapshots also include actual caller bytes. Exact expected full-file digests are pinned. The source snapshot is an integrity boundary, not evidence that source was compiled or matches the BIN. Mutation checks change real decoded instruction fields and call the same decoder; tests also feed actual mutated BIN bytes to the analyzer and include a synthetic positive and negative writer-pattern vector.

`local_checks_passed` reports only these local checks. `passed` and `global_passed` are always false and CLI exit status is always 1, even on local success. Both snapshots are attempted even on failure. No C, target, compiler, hardware or simulator is executed; no source, global or old experiment is modified.
