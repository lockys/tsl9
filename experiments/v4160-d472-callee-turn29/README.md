# V4.1.60 d472 callee: bounded static evidence (turn 29)

`probe.py` reads the actual local reference BIN, assumes file offset 0 maps linearly to RV32 address `0x8000`, and decodes only the specified call and three target instructions. This mapping is an analysis assumption. It uses Python's standard library only; no target execution, hardware or compiler.

* Local BIN: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`.
* Local source: `src/native/receive/state_leaf_reads.c`, SHA-256 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`, with one `Original D472..D47C` marker and following symbol. These local identity checks are not historical authentication; source is not the decoding oracle. Both files are reread and compared after analysis.

| PC | Bytes | Static decoding |
|---|---|---|
| `0x146c2` | `ef801fdb` | JAL x1, target `0xd472`, link `0x146c6` |
| `0xd472` | `17f5ff1f` | AUIPC x10, `0x1ffff000` |
| `0xd476` | `035505af` | LHU x10, -1296(x10); address `(0xd472 + 0x1ffff000 - 1296) mod 2^32 = 0x2000bf62` |
| `0xd47a` | `8280` | C.JR x1: target `(x1 + 0) & 0xfffffffe` |

If x1 still contains the JAL link, the C.JR target is `0x146c6`; bit 0 is cleared even for an odd x1. No memory is read by the probe, and memory content, successful access and instruction reachability are unknown. This is not proof of function boundaries or operational semantics beyond the decoded bytes.

Run `python -B experiments/v4160-d472-callee-turn29/test_probe.py` and repeat with `python -O -B`. Tests mutate every bit of the actual four instruction encodings, verify rejection, identity drift and post-read changes without leaking evidence, and check normal and optimized CLI behavior. Running `probe.py` directly in either mode emits JSON with top-level `passed: false` and exits 1 even when the bounded checks pass; errors also leave evidence null. Mutations are in memory or temporary copies only.
