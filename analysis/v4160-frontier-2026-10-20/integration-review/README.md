# Independent ID2966 direct-frontier integration review

Passed with no blocking findings. This scope independently parses existing successful ELF artifacts and the fixed original bytes using a host-only stdlib checker. It does not execute a producer, compiler, linker, RV32 program, emulator, network request or hardware operation. Only this review directory was written; the sealed materialized/core-flow reviews and D were not changed.

Reviewed composite receipt: `experiments/tsl9-v4160-startup/build/extension-3218cddfb4a445f7b6bc48cbcea9144f/verification.json`, SHA-256 `c24635aae7a2ef36f8322e313a5fb5f8eec85d9976a1c41d2e4c06a3133ddefc`. The original is the 76800-byte ID2966 image, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Original coordinates use the retained `0x8000` analysis model, without physical address or hardware identity attestation.

The composite builds from core-flow, so preservation of the separate materialized stage is checked explicitly against authoritative receipt `extension-07107db8a99d4ded9f6f4c1bdcc5dd85/verification.json` (SHA-256 `a5287fc00c69738ce6accdb4cf6d3050b5c1baeec37e8b91c2e3a8986db3f96e`) and its already sealed independent review. All materialized allocated storage, bytes, flags, 145 global provider/view identities, 233 local symbol views and the complete 554-entry semantic RELA multiset remain intact. The four original ABS address literals remain address constants, without supplying code or memory. Callback and bounded-readonly module metadata and inputs are unchanged.

| Actual artifact check | Result |
|---|---|
| New physical captures | Ten true FUNC bodies, 762 bytes, no overlap or duplicate storage |
| Total original bytes | 7068 code + 459 RO = 7527 file-backed bytes |
| Allocations | 63 total: 62 file-backed plus the unchanged 35160-byte NOBITS carrier |
| Semantic references | Materialized 554 + exact frontier 33 = 587 RELA |
| New native references | 19 direct control transfers and seven own-anchor AUIPC/LO12_I pairs |
| RAM address views | 27 NOTYPE size-zero views into the existing carrier; no runtime values or object extents supplied |
| UND frontier | 83 distinct addresses: 71 direct-code, 11 opaque materialized and one resident-ROM entry |
| Captured indirect transfers | 83 indirect calls, 45 returns via RA and one non-return indirect tail |
| Strict final link | Actual logs fail only for the exact 83 UND names; no strict ELF exists |
| C11/C++17 | Actual relocatable objects and numeric witnesses are separately byte-identical |

The actual C/C++ merged-object SHA-256 is `d0cd61eb7bb7ea7d70e3026cbe65d31a583d9807ab93e5bd13c0b52d0514a643`; numeric-witness SHA-256 is `fa1a49eb2f9d2983b8d4b6827dd3c7db741bd0f3d7aac3f7ec5e42775144673a`. Numeric witness bindings are only an original-position byte-check fixture; they supply no missing body or data and must not be executed or flashed.

All new CFG instruction widths, raw bytes, control-flow kinds and successors were independently decoded and compared. Reachability covers every one of the 762 admitted bytes, including reachable instructions after earlier RETs. The finite CFG uses normal callee-return continuation as a premise. At `0x19B54`, original `c.jr t1` is a non-return indirect tail, with no newly written link register. Its actual target and ABI remain unknown; it is neither a returning call nor a replacement RET. No unbounded callee closure or new data extent was inferred.

Three distinct ABS cases are kept separate:

- The generic composite stage's existing actual countercase changes the original callback NOTYPE address view `__tsl9v4160_address_16f00` to ABS. It is rejected and does not constitute a new FUNC mutation test.
- Standalone `ABS-provider-combined.o` supplies missing callee `__tsl9v4160_call_18f56` as ABS STT_FUNC, size zero and value `0x18F56`, without a body. The independently checked missing-frontier gate rejects this masquerade.
- Standalone `captured-FUNC-SHN-ABS.negative-fixture` changes only the `st_shndx` of captured `__tsl9v4160_call_18e1c` to SHN_ABS. Original FUNC type, size106, section-relative value0, body bytes and all relocations stay intact. The independent true-section provider gate rejects it.

The actual dropped-control-reference and changed-PCREL-HI-addend fixtures also fail the independent exact semantic multiset gate. Both language modes are checked using final standalone receipt `native/build/b3b40766b43445809e90421ed3c4931b/verification.json`, SHA-256 `fb0293a106c72dcf6cfb6886ff4e4d89d133c57796e69dc306a74fdb753ca7b0`. No component audit script was executed by this reviewer.

The previous `1AB34..1AB37` carrier retains its local signed-byte-read proof and NOTYPE address view. It remains a minimum enclosing observed local read, not proof of the original complete object's size or type. All six new Flash materialized addresses remain opaque UND. Unknown ROM parameters, pointers and lengths are not transformed into data, function prototypes or provider implementations.

`review.json` records the receipt and input hashes, exact original interval ledger, current and retained symbol roles, new raw direct/PCREL references, all captured indirect transfers, ten CFG coverage proofs, actual negative fixture hashes and five frozen document hashes. Replay is read-only and byte-exact:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-frontier-2026-10-20/integration-review/inspect.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --receipt experiments/tsl9-v4160-startup/build/extension-3218cddfb4a445f7b6bc48cbcea9144f/verification.json --document experiments/tsl9-v4160-startup/README.md --document experiments/tsl9-v4160-startup/FRONTIER.md --document apk-analysis/tsl9-v4160-frontier-2026-10-20/README.md --document apk-analysis/tsl9-v4160-frontier-2026-10-20/native/README.md --document apk-analysis/tsl9-v4160-frontier-2026-10-20/REPLAY-NOTES.md
```

This command needs the retained original W workspace and receipt/artifact paths. A copied review is not a self-contained destination build; the parent's destination fresh-build comparison is separate evidence. After sealing, `--write` is refused, and default replay verifies the review bytes and three-member seal.

No complete firmware, original C ABI, whole-program closure, precise MCU/PCB, physical memory/stack, IRQ/ROM contract or BLE/OTA compatibility is established. `target_ready=false` and `native_bin=false`; the original goal remains incomplete.
