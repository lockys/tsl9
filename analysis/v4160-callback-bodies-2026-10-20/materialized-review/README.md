# ID2966 callback consumer and remaining materialized references

PASS within the stated static scope. The actual fbae C11/C++17 ELF has 63 genuine UND: 62 materialized-only names and the direct resident-ROM entry. This fresh ledger checks all 98 AUIPC/own-LOW pairs for those 62 names against original instruction fields, actual ELF relocation targets/anchors and 99 bounded radare2 contexts. Every named address is outside the current 547 allocated storage ranges. `raw-ledger.json` contains the exact per-PC bytes, registers, relocation records and contexts; `review.json` adds bounded consumer roles and separates historical interpretations from newly observed reference sites. The two scripts write only this new review folder.

The source is the original 76800B ID2966 image, SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, base8000. The baseline receipt is `experiments/tsl9-v4160-startup/build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c/verification.json`, SHA256 `683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee`; the actual object SHA256 is `27102f00c7398039e34d0aacf9af6843ddcb444861ae5de27163c5dbfd6353a7`. Those are retained inputs, not a new integration result.

## Four specific callback-value paths

| Address formed in a5 | HI / LOW PCs | Wrapper entry | Direct tail to F47E |
|---|---|---|---|
| F4D0 | F68C / F690 | F688 | F6AC |
| F4D0 | F6BE / F6C2 | F6BA | F6DE |
| F578 | F6F0 / F6F4 | F6EC | F710 |
| F578 | F722 / F726 | F71E | F742 |

Each wrapper copies its entry a0 into a2 and entry a1 into a3. After forming a5 it only writes a4, a1 and a0 before the direct tail. On normal entry to F47E, F48E branches away when a2 is zero; F490 branches away when a4 is nonzero. The remaining path stores zero through a0, sets a0=0, and executes F498 `C.JALR a5`, with RA continuation F49A. The four known values therefore have a concrete conditional code-pointer consumer. This proves neither a general callback ABI nor the domain of arbitrary incoming a5. Memory faults, runtime code mutation and physical execution are not assessed.

Scanning all 6258 actual relocation records as numeric S+A finds exactly those four references to entry F47E. No record targets F498 directly; the recorded mid-body references are internal branches and one LOW-anchor reference. This is an inventory of represented captured references, not proof that arbitrary runtime pointers cannot enter mid-body.

The a2=0 path has a separate use: it saves the incoming a5 on the stack across the direct F1C2 call, reloads it, and, if a4 is zero, passes a0=a5 to 90B0. That path does not call F498. Opaque callees' memory effects and ABI remain unknown. Three host-only negative fixtures alter a guard, a materialization register or the C.JALR register and are rejected by the raw predicates; no original RV32 instruction is executed or emulated.

The proposed F4D0..F578 and F578..F630 body intervals were separately read from original bytes and checked with r2. Within those 352B there are six direct calls: 82A8, 9124 and F1C2 twice each, all already backed by actual baseline section providers. Sixteen normal AUIPC pairs comprise fourteen existing-RAM operands and two self-address values: F4F2 forms F4D0 in a0 before F502→9124; F5B2 forms F578 before F5BA→9124. The bodies contain no newly observed indirect transfer or flash literal/table read. RAM/stack bit manipulation and helper calls do not establish their product function or external ABI. These observations support preserving each original address name as NOTYPE0 and providing a separate real captured FUNC helper; this folder generates no native provider.

## Branch-specific setter correction

The prior sealed materialized review's `new_pointer_tables.setter_observed_limit=17` summarized three branches too broadly. New raw proof gives:

| Pointer | Pointer-value path | Value stored at BF86 |
|---|---|---:|
| 1A430 | EFAC → EFB4/EFB8 → EFBC | 17 |
| 1A454 | EFEE → EFF6→EFB4/EFB8 → EFBC | 17 |
| 1A478 | EFF8 → F000/F004 → F008 → F00C→EFBE | 53 |

Both paths join EFC2/EFC6, which stores the selected limit as a halfword at numeric2000BF86; pointer stores target2000BF88. In particular F008 is raw `93075003`, LI a5,53. The older seal, source bytes and receipts are unchanged. This is a documented interpretation correction. It does not establish the lifetime of freshly loaded pointer/limit/counter state, alias freedom, IRQ ordering or a 34B/106B carrier extent. No data provider is proposed for these three addresses.

## Remaining limits and next work

The ledger distinguishes two newly proved conditional code-pointer values, five historically recorded trampoline uses, key/address arguments, stored pointer fields, unknown ROM/indirect-call parameters, and directly indexed reads whose domains remain open. Those labels describe observed consumers, not original object types. The old57 surviving address interpretations are carried forward only with their pinned historical source and matching observed pairs; all current actual pairs are independently re-read.

1AB58 still has only the observed seven byte reads at offsets+1..7; byte0 and an eight-byte object are not proved. `address-anchor-evaluation.json` describes a possible future typed data-anchor model without implementing it: a section-relative, size-zero NOTYPE at the one-past end of the true old1AB50 eight-byte carrier, plus a separate seven-byte carrier at1AB59..1AB60, leaving byte1AB58 unallocated. This requires exact carrier identity, offset/type/size checks, current consumer-domain checks and negative cases. It is neither an existing-code view nor ABS, and it does not assert a shared original C object. Current generic behavior and the base UND are unchanged.

1AAE8's first-index lifecycle, aliases and missing744B remain unknown. The old conditional296B copy-source proof and its destination/SP/no-wrap requirements are retained. The baseline's fourteen relative-table consumers plus two self-PC computed sites remain its sixteen known domains; no new finite dispatch was found here. Resident ROM, dynamic pointers, IRQ/C ABI, full-image aliases, hardware and OTA remain unproved. No ROOT/D/old-seal edit, network access, target execution, emulation, native generation or BIN operation occurred.

Offline replay in the original W snapshot uses the existing Python and r2 paths recorded in the reports:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/inspect-materialized.py
python -X utf8 -B apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/prove-consumers.py
```

Historical ELF readers, raw decoder and evidence paths are hash identified; copied evidence does not by itself establish a destination replay. `seal.json` freezes this folder after a read-only byte/hash check. Further research belongs in a new scope.
