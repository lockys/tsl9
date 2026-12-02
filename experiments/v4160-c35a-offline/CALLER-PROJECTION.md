# C35A caller projection — bounded offline replay

The local slice is modeled and tested below; it is not a whole-function, integration, hardware, or C ABI proof.

The inspected original `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` has SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Using raw mapping base `0x8000`, the bytes at `0xc35a` are `17050020034585bb8280`. The bytes at `0x13474..0x13498` are `ef800f948347610216055d8d2303a102ef807fed834761021a055d8d2303a102ef901f8b`.

Read-only radare2 disassembly, from instruction boundary `0x13474`:

| PC | Instruction |
|---|---|
| 13474 | `jal ra, 0xb5b4` |
| 13478 | `lbu a5, 38(sp)` |
| 1347c | `slli a0, a0, 5` |
| 1347e | `or a0, a0, a5` |
| 13480 | `sb a0, 38(sp)` |
| 13484 | `jal ra, 0xc35a` |
| 13488 | `lbu a5, 38(sp)` |
| 1348c | `slli a0, a0, 6` |
| 1348e | `or a0, a0, a5` |
| 13490 | `sb a0, 38(sp)` |
| 13494 | `jal ra, 0xcd44` |

A projection beginning at `0x13484` stops immediately before executing `0x13494`; this avoids assuming that the preceding `0xb5b4` or subsequent `0xcd44` provider returns. The immediately preceding block instead requires a synthetic incoming `a0` if examined separately. These are local instruction observations, not inferred function boundaries.

## Replay and independent expectation

`caller_projection.py` decodes a deliberately bounded RV32/RVC subset from the original caller bytes and either the fixed original leaf or freshly compiled and linked candidate getter code. The JAL is actually decoded and executed, writes `ra=0x13488`, and the leaf's actual `c.jr` returns to that address. The replay stops *before* fetching/executing the external call at `0x13494`. Unsupported instructions, unmapped fetches and budget exhaustion fail closed. Code and data are separate synthetic address spaces: self-modifying code is not modeled. RAM is one shared byte dictionary, so `sp+38 == 0x2000bf12` is a genuine alias, not two copies.

`test_caller_projection.py` checks all 256 leaf byte values in both distinct and alias configurations against an independent arithmetic/state oracle: `a5=old RAM[sp+38]`, `a0=(leaf_byte << 6) | a5`, and `RAM[sp+38]=a0 & 255`; `ra=0x13488` and all other registers are unchanged. It checks the full ordered instruction-PC trace including the real `ret`, and the ordered leaf read, caller read and caller write. It tests both the pinned BIN leaf and fresh C and C++ candidate getters (volatile scalar, same recorded flags as `spec-v1.json`), compiled and linked to actual ELF files with `--no-relax`. The existing ELF reader and validation check entry, executable section, symbol, undefined symbols and relocations; program-header mapping is checked only when PT_LOAD is present, as detailed below. Input BIN, reader, spec and tool hashes are checked. These candidate getters are test-generated alternatives, not modifications of the formal owner and not a claim that its private `void/noreturn` port has an ordinary getter prototype.

Injected leaf-read, caller-read and caller-write faults check the faulting PC, complete register snapshot, unchanged RAM, exact attempted-access events and trace. In the alias case a read denial at the shared address necessarily faults the leaf first; a caller-only read failure at that same address is not claimed. In-memory mutations of original caller instructions, original leaf load, and fresh ELF leaf instructions include JAL, shift, store, signed load, address computation and return controls; they must fault or fail the independent oracle. Mutations are confined to byte copies, not artifacts on disk.

## ELF mapping evidence and trust limits

Every successfully validated actual linked ELF and in-memory ELF control is reported individually on stderr as `ELF-VALIDATION`, with its label, SHA-256 and the actual `validate_elf` result. The two fresh linked ELFs in both runs were **load-mapped** (each SHA-256 `c9b5f3abf065b3876ccb9fb1122622871ba3fc6de4d137f48551a61fad7908e6`); all six instruction-mutated ELF copies were also reported **load-mapped**. The C and C++ outputs happened to have identical hashes in these runs. The test additionally changes the PT_LOAD header types in copies of each ELF: both yield **section-only**, while removing execute permission from the covering PT_LOAD is rejected. Those no-load copies are classification controls, not the linked ELFs used for replay.

The validator **does not require PT_LOAD**: it accepts section-only ELF when none exists, with no PT_LOAD mapping guarantee in that case. When PT_LOAD exists it requires one executable, file-backed mapping covering the leaf with consistent offsets and validates the applicable segment constraints. The replay uses extracted section bytes in its own synthetic code map; it is not an ELF loader or proof that a device would load the file.

Hashes, local pins, local files and the Python interpreter used for these runs are not attacker-resistant trust anchors. They help detect accidental drift relative to the locally stored expectations; coordinated alteration of the artifacts, pins, tests, tools or interpreter can evade them. In-memory mutants are instruction/semantic negative controls, not proof against coordinated tampering with recomputed hashes.

## Verification

With `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`:

```text
python -B experiments/v4160-c35a-offline/test_caller_projection.py
python -B -O experiments/v4160-c35a-offline/test_caller_projection.py
```

Both passed: 4 unittest methods each, including 1,536 normal executions (3 leaves × 2 RAM layouts × 256 byte values), fault cases and instruction mutations. `-O` here is Python optimization; leaf compilation uses the recorded `-Oz` profile in both runs. No device execution is involved.
