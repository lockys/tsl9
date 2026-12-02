# ID2966 residual-code independent integration review

PASS; no blocking findings. This review parses actual ELF32 records and original instruction fields independently. It does not call the producer's inspector or build entry point, execute or emulate RV32 code, access the network, or modify producer inputs.

The final C11 and C++17 objects both hash to `27102f00c7398039e34d0aacf9af6843ddcb444861ae5de27163c5dbfd6353a7`. Final receipt `experiments/tsl9-v4160-startup/build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c/verification.json` hashes to `683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee`. The numeric witness hashes to `8de01eb17483fc740132941f2ba5c3905975d49aad114614ccd3a62b061ae48d` in both modes. Every file-backed allocation in that address fixture matches the original ID2966 image bytes.

The actual e108 baseline comparison preserves all 545 prior allocated sections, including unlinked bytes, linked witness bytes, ELF type, flags, size and alignment. All 667 prior allocated globals and the complete 3461 allocated-local-symbol multiset, including unnamed section symbols, remain. All 6256 original relocation records retain both their symbolic role/addend multiset and their normalized numeric semantics. Historical source, plan, CFG and verifier hashes remain unchanged. The previous independent review and seal are verified without rewriting them. Its old ROOT README hash is checked against the still-present D preimage; the new W ROOT README is an intentional, separately pinned document update.

The only additions are two section-backed FUNC12 fragments, 9AE4..9AF0 and F666..F672, containing eight original instructions and two RA returns. Raw fields establish a width-four store of 2 to numeric address 40010814 and a width-one store of 1 to 2000BF99. These calculations do not establish peripheral identity or physical effects. The F666 fragment has exactly two semantic relocations: HI20 type23 to the existing true RAM OBJECT35160 plus 0x7F99, and its own-anchor LOW12_S type25. No RAM, address view, literal, relative table, branch, call or tail was added. The two previously undefined FUNC names now resolve to their real section storage, with no ABS substitution.

Standalone C11/C++17 objects and all eight actual negative fixtures per mode are reopened, hash checked and rejected by this reviewer's predicates. The fixtures cover wrong LOW type, altered HI addend/target, altered LOW anchor addend, actual FUNC changed to ABS, changed code bytes, an ABS OBJECT masquerading as RAM, and extra storage. The actual integrated residual-code object is independently checked against the same original-byte and relocation contract.

The final artifact has 52898B code, 3008B RO, 547 allocated sections, 6258 RELA, 669 allocated globals and 3466 allocated locals. All 27 RAM views, two existing-code views, 534 relative expressions and 16 previously proved local computed-dispatch sites are retained. There remain 178 indirect-call sites and 56 indirect-tail sites; RA returns increase from 436 to 438. Scanning all 6256 prior normalized S+A records anywhere inside the two new fragments finds only the existing JAL references B192→F666 and 1557E→9AE4. The 534 relative-table targets and the pinned 8520 computed edges add no incoming target in these fragments. These are bounds on captured evidence, not a claim about arbitrary runtime indirect pointers.

Strict final linking still fails for exactly 63 genuine UND: resident ROM plus 62 materialized-only names. No strict ELF is emitted. The address witness only restores known numeric addresses for byte comparison; it is not an executable firmware or a missing provider. Callback/ROM/IRQ/C ABI, uncaptured runtime targets, 1AAE8 initial-index lifecycle/alias and its missing 744B, physical memory, hardware and OTA remain unresolved. No BIN or target-readiness claim is made.

Replay from this original W snapshot with the existing host Python:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py --integration
```

This command only parses retained files and writes this review folder's two JSON reports. It uses a hash-pinned decoder by extracting only `cj` and `flow` through AST, avoiding the source module's top-level operations. Absolute historical artifact paths and the old D README preimage are intentional replay dependencies. After delivery replaces that D README, its historical preimage must be supplied from the documented backup rather than treating the new README as old evidence. A copied report is historical evidence; destination compilation/readback is a separate parent receipt.

`review.json` is the final machine-readable result, `standalone-review.json` retains the narrower standalone checks, and `final-audit.json` seals this folder's members. No old scope was edited.
