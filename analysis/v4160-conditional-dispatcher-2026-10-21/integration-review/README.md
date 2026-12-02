# Independent conditional-dispatcher integration review

PASS for the pinned current artifacts. The review independently reopens both actual ELF modes, numeric witnesses, original retained instruction evidence, source seals and all 26 actual negative fixtures. It preserves all prior 599 allocations and their bytes/flags/types, complete global/local symbol multisets and 6672 semantic relocations, then admits only one 96-byte executable fragment with seven relocations and a private GLOBAL NOTYPE0, size-zero storage label. No FUNC or canonical opaque provider is added.

Current totals are 600 allocations (599 file-backed), 56004 code bytes, 3676 RO bytes and 6679 semantic relocations. There are 762 allocated globals and 3750 full local identities (3149 named plus 601 unnamed SECTION symbols). All 23 genuine UND identities remain unchanged: 22 materialized-only identities and the ROM entry. Actual static counts are 179 indirect calls, 56 non-return indirect tails and 476 returns; 534 relative words, 27 RAM views, two existing code views, one separate data anchor and 16 known finite dispatch domains remain preserved.

All 38 original instructions and five direct controls in the conditional 901A fragment are checked from their bits. The null-callback path skips slot clearing and invocation; mode-zero slot clearing occurs only after a nonzero callback check. The new 9058 indirect call has an open target domain. The current anchor, local-read-domain and conditional-dispatcher certificates bind to the exact current object/witness hashes and include current known ingress checks. C11/C++17 artifacts and certificate results match. Strict final linking still fails for exactly the original 23 UND names and produces no ELF.

The return path XORs the then-current s0/s1 and keeps the low 16 bits. After a callback, this equals clearing the originally selected mask bit only if the callback returns normally and preserves the s0/s1 values expected by this code; that calling convention remains unproved.

This supplies conditional original code storage while canonical 901A and all 16 opaque identities remain UND. It proves no original ROM entry, callback ABI, arbitrary caller, slot writer/alias/IRQ ordering, physical memory, firmware BIN, OTA or hardware behavior. No target execution, emulation, network, ROOT/D edit, producer replay or old rebuild occurred. During reviewer development, the RV32C funct3 field extraction was corrected to bits 15..13; this was a checker correction, with producer and artifact bytes unchanged.

Read-only byte-exact replay from the original workspace:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21/integration-review/audit_current.py --check
```

For a copied evidence directory, invoke that copy's script with `--workspace` set to the existing original workspace absolute path. The audit uses immutable prior receipts/artifacts rather than requiring a mutable current D README to retain a historical hash. `final-audit.json` pins this README, `review.json` and every transitive local parser helper; `--check` writes nothing. Historical `baseline-contract.json` is preparation evidence, not an input to the final replay.

The three `superseded-doc-pin-attempt-*` files retain an earlier review/README/seal attempt. Its first read-only replay failed because the parent subsequently clarified the callback register-preservation condition in CONDITIONAL-DISPATCHER.md. Independent comparison found only that document's size/hash and document-pin changes; all machine/source/artifact gates were unchanged. That attempt is superseded, not an accepted final review or a native/machine failure. The accepted review pins the final clarified document.
