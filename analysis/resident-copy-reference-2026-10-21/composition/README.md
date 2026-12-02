# Actual BC + UB + reference-copy + existing Flash-engine composition

Both C11 and C++17 `/W4 /WX` host builds pass23 groups /34,613 assertions. They link the actual `boot_command.c`, `uid_helper.c`, new `reference_copy.c`, `boot_fp_bridge.c`, existing `flash_page.c` and this scope's independent harness. All use one synthetic SRAM/known-mask store. Thirteen source/dependency hashes are read back after all six builds; no parent source, native project, D or old sealed evidence is modified.

UID path: BC_IDENTITY delegates to the full UB bridge, builder and local comparator. Its two actual UB_COPY requests delegate to RP8+6 byte copies, with38 primitive effects including two MMIO save/clear/FENCE/restore/RETURN sequences. The local comparison drives S acceptance and U mismatch; it is not a supplied identity scalar. Tests also mutate mode before S's fresh read, change the second freshly loaded slot, present unknown target bits, corrupt the normalized target and select RP_PHYSICAL_UNKNOWN. Unknown bindings halt before inventing copy effects.

W path: the deliberately unaligned synthetic payload is20009201, source20009203, aligned stage20009200. Page parsing precedes the original1024-byte forward stagecopy, which overwrites the three-byte earlier prefix. RP performs2053 primitive effects. Four BC_PROGRAM256 calls then go through the actual BC→FP bridge into the unchanged FP_BOOT engine:256 live SRAM words /616 FP requests /four CSR-clear-and-set wrappers. BC reads256 Flash words, each before its fresh SRAM word, then requests the empty W reply only after equality. The harness provides MMIO/register/Flash storage effects; it does not duplicate the Flash engine's unlock/erase/program/control algorithm.

Live effects are exercised twice in one W activation: the RP provider modifies the next source byte after a write, and the FP provider modifies the next source word after a store, plus each quarter's first word at CSR_CLEAR. Stored word requests must equal current shared SRAM, and final synthetic Flash equals final stage SRAM. The ordinary parser payload90AA produces aligned source90AC; the suite separately confirms that this path skips RPstagecopy and still uses the existing FP engine. The unaligned full-copy test covers offset3, not an unproved claim about all arbitrary aliases.

Nonreturn remains explicit. UID's second copy blocked at global write12 leaves11 completed bytes, only the first restore, MMIO cleared and comparator not entered; BCsp retainsB-32. RP budget8 leaves two stores and three reads withB-48. W RP HALT/TRANSFER prevents FP. FP HALT at store68 preserves67 words, two CSR clears and one CSR set without readback/reply. No cleanup/finally restore is invented. A read32 MMIO result with unknown mask can return and later restore that same unknown mask; a provider that rejects the restore halts with the preceding byte effects intact.

Direct RP cases check forward-overlap `ABCDE,dst=src+1,n=4` produces `AAAAA`, while null destination and zero length still issue prelude/FENCE/restore/RETURN without payload reads/writes. A readback-source mutation after the Flash read causes the original silent mismatch behavior, not a fabricated W acknowledgment. Page96 does not enter RP or FP.

Four actual compiled countercases are sealed: C/C++ copies with the MMIO prelude/restore removed fail at the first READ8 phase assertion; C/C++ UID-copy scalar stubs fail the full S-helper return assertion. Each mutant compiles successfully and exits1, with its own source/executable/log hashes. The positive objects are unchanged.

`review.json` records exact receipts, source hashes, counts and remaining gaps, and binds the sealed version audit. Read-only replay rehashes sources, fixtures, executables, logs and all seal members without executing binaries:

```powershell
python -X utf8 -B apk-analysis/tsl9-resident-copy-reference-2026-10-21/composition/check-composition.py --check
```

Fresh positive commands are `verify.ps1` and `verify.ps1 -Cpp`; fresh actual countercases add `-Countercase no-mmio` or `-Countercase uid-stub`. Each creates a new build directory outside the already sealed snapshot's member set.

This closes the declared synthetic software data path, not the original physical resident identity, callback ABI, instruction execution/coherence, real MMIO/CSR/Flash success, BLE delivery, startup or OTA readiness. The reference profile remains explicitly Dec2023 V1.31; it does not replace the old V1.30 profile. Source bytes are synthetic, no real UID or serialized control packet is used, and no original/rebuilt target code is executed/emulated.
