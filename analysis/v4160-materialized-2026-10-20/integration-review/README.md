# ID2966 materialized-layer independent artifact review

Passed, with no blocking findings. This reviewer parsed existing successful artifacts and the pinned original bytes using a separate host-only stdlib ELF32/raw-instruction checker. It did not run a producer, compiler, linker, RV32 program, emulator, network request or hardware operation. Only this review directory was written; the prior core-flow review and its seal remain unchanged and are hash-checked.

The admitted successful receipt is `experiments/tsl9-v4160-startup/build/extension-07107db8a99d4ded9f6f4c1bdcc5dd85/verification.json`, SHA-256 `a5287fc00c69738ce6accdb4cf6d3050b5c1baeec37e8b91c2e3a8986db3f96e`. The fixed 76800-byte ID2966 original has SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; file offsets use the already adopted analysis base `0x8000`, without physical address or hardware identity attestation.

The actual C11 and C++17 artifacts independently agree:

| Check | Result |
|---|---|
| Allocations | 53 total: 52 file-backed and one existing 35160-byte NOBITS carrier |
| Original file bytes | 6306 code + 459 RO = 6765; all exact, with no physical overlap |
| Semantic RELA | Every old 437-entry multiset preserved, plus exactly 117 new entries = 554 |
| New raw references | 93 direct controls and 12 own-anchor AUIPC pairs, including two LO12_S stores |
| Existing identities | All 129 allocated global providers/views and 163 allocated local views preserved; four existing ABS address literals unchanged |
| New symbols | Seven FUNC, five code NOTYPE size-zero views, one OBJECT size-three carrier, one RO NOTYPE size-zero view; eight physical captures |
| RAM views | 26 section-relative NOTYPE size-zero views, with no supplied runtime values or invented object extents |
| Unresolved frontier | 84 distinct addresses: 78 direct-code, five opaque materialized and one resident-ROM entry |
| Indirect raw instructions | 79 indirect calls, 30 returns via RA, no other indirect jumps within the captured code |
| Strict final link | Existing actual logs fail only on the exact 84 UND names; no strict ELF exists |
| Numeric witness | Exact original bytes/positions; numeric UND bindings supply no implementation and are not firmware |

The C/C++ relocatable object SHA-256 is `2d24813864b11eb781613f9f46ed05a5034f8f6ef41b7d79d7ecc906740cffa0`; the C/C++ numeric-witness SHA-256 is `71c8bd9a19ce0d76f62bcefc2daef5be041af37329cc52d3d0a02cebe1c1f9bd`. Existing actual countercase bytes differ only in the selected symbol's section index: `__tsl9v4160_address_16f00` becomes ABS and the independent provider gate rejects it. This stage tests a NOTYPE address view, not a FUNC mutation; original old FUNC providers are independently preserved with section, type and size.

The `1AB34` carrier's `[1AB34,1AB37)` span and hash are independently tied to the original caller at `8E88..9008`. Native `8F3A` LBU, `8F3E` ANDI 3, `8F40` BEQ skipping index three, `8F44/48` base construction, `8F4C` pointer addition and `8F4E` signed LB yield the local domain `{0,1,2}`. Static CFG dominators and the uninterrupted chain establish this under normal callee-return continuation. This proves only the minimum enclosing observed local read, not a complete original object, original C type, arbitrary-entry behavior or unknown ROM memory effects. `19DEC` and `19DFC` remain UND; arguments 13/16 do not establish their read extents.

`review.json` records exact source/plan/CFG/proof and artifact hashes, original interval ledger, direct/PCREL references, all indirect instruction sites, provider roles, local read proof and the four frozen document hashes. The standalone callbacks' CFG and caller-role claims remain bounded and do not establish a C ABI, actual ROM callback semantics, complete program closure or physical compatibility.

Run the checker from the original workspace without `--write`:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-2026-10-20/integration-review/inspect.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --receipt experiments/tsl9-v4160-startup/build/extension-07107db8a99d4ded9f6f4c1bdcc5dd85/verification.json --document experiments/tsl9-v4160-startup/README.md --document experiments/tsl9-v4160-startup/MATERIALIZED.md --document apk-analysis/tsl9-v4160-materialized-2026-10-20/README.md --document apk-analysis/tsl9-v4160-materialized-2026-10-20/REPLAY-NOTES.md
```

Replay requires the original workspace and original receipts/artifacts at their retained paths; copying this review does not make it a self-contained destination build. The default read-only mode requires byte-exact `review.json` and validates the three-member seal. `--write` refuses a sealed directory. A destination fresh-build comparison is separate parent evidence.

No target-ready or flashable BIN is claimed. Unknown direct/indirect bodies, opaque data, ROM ABI, MCU/PCB, physical memory/stack, IRQ and BLE/OTA acceptance remain unresolved. The original user goal is not complete.
