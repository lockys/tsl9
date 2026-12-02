# Opaque-address conditional entry triage

The current 599-allocation C/C++ objects retain all 16 original opaque names as GLOBAL NOTYPE, size zero, UND. A fresh scan of 6,672 semantic RELA and original instruction bits finds the same 17 HI/own-LOW materializations as the sealed resident-interface report. There is no new captured direct-control, relative-table target, or linear/return-continuation ingress into the diagnostic bodies. All 534 actual relative expressions were checked. The two already-proved local computed dispatch domains remain in 0x855A..0x8596.

Only 0x901A is selected for a later conditional execution-fragment component. Its original [0x901A,0x907A) bytes form a 96-byte, 38-instruction graph with no holes, no old-storage overlap, five local direct-control edges and one HI/own-LOW pair. At 0x9034/0x9038 the pair materializes RAM 0x2000BE08; 0x9040 loads slot+4 into a3, the 0x9042 zero guard skips the call, and 0x9058 C.JALR a3 returns to 0x905A. The pinned earlier registration proof shows conditional stores of input pointers at slot+4. This proves a conditional consumer mechanism in original bytes; it does not prove that the opaque resident invokes 0x901A or establishes a C ABI. Its original canonical name must remain UND. A distinct NOTYPE label may identify the captured storage.

The broader ten-entry diagnostic was already completed before the producer was limited to 0x901A. These are explicit assumed-entry decodes, not nine additional callable providers:

| Assumed entry | New reachable bytes | Raw ranges | Unknown indirect sites |
|---|---:|---|---:|
| 901A | 96 | 901A..907A | 1 |
| B0D0 | 44 | B0D0..B0FC | 0 |
| 11442 | 160 | 11442..114E2 | 1 |
| 119C8 | 2878 | 119C8..12506 | 32 |
| 17476 | 120 | 17476..174EE | 4 |
| 1995C | 134 | 1995C..199E2 | 5 |
| 174EE | 212 | 173EE..17476 and 174EE..1753A | 3 |
| 1979A | 30 | 1979A..197B8 | 1 |
| 197BE | 50 | 197BE..197F0 | 0 |
| 197F0 | 364 | 197F0..1995C | 0 |

The union is 4,088 bytes in seven physical ranges. No old allocation overlaps any diagnostic instruction. The 120-byte hole in the 174EE root's span is another candidate's 17476 body, not padding. That graph follows its actual backward branches to 173EE and 17442 and retains two unknown indirect tails. Direct callees reached from these assumed graphs are listed as conditional dependencies; many lack providers. They are not new independently reachable current-baseline direct uses. The other six opaque values (19DE0,19DEC,19DFC,1A0D8,1A69C,1AB1C) remain pointer arguments to opaque resident calls and are not decoded as entry points.

The prior resident-interface report supplies pinned source contexts for six nominal 0x40080 arguments, one 0x401C4 record, and the 0x400A4 record chain. Candidate V1.40 header names and candidate ROM snapshots are not original resident code or ABI proof. Record stores of 1979A/197BE/197F0 and code-like bytes do not establish callback invocation.

Run `python triage-opaque.py --check` from any directory. This rechecks both actual ELF modes, source pins, old CFG boundary evidence, original raw instruction graphs, r2 output, normal PC-relative pairs, exact current HI/own-LOW ledger, and ingress scans. It writes nothing in check mode. `passed` means bounded static consistency, not firmware readiness or whole-function recovery. No target code, emulator, hardware, network, native provider or BIN is produced by this scope.
