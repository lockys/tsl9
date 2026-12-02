# 105c4 formal split — partial, not approved

This is a bounded static investigation, not a formal candidate or a build. No `src` file was modified, no source script was run, and no target or hardware was run. `probe.py` reads the current source and decoded reference BIN in memory; it always reports `passed: false` and exits 1 even if its limited observations succeed.

## Observations

`src/native/receive/feature_state_records.c` SHA-256 `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`: `REGION` is used/noinline/noreturn/aligned(2); `REGS`, `LIVE`, `PORT` bind and preserve registers using inline asm. 105c4 reads an unsigned byte at a0+3, subtracts 4, tests zero, manually emits compressed return, then uses unreachable. Its nominal `void(void)` prototype is a register-port artifact, not an established C ABI.

Two address references occur in that source, not direct C calls: 1094c loads the function address into a0 before call 1083c; 10be4 loads it into a3 before jumping through 10bbe to 107c6, which moves a4 to a0 then does `jalr a3`. This source-level search does not prove that no other callers or aliases exist elsewhere.

The reference file SHA-256 is `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, mapped at 0x8000. Script checks opcode bitfields and signed immediates, not a listing or executed code:

| PC | bytes | decoded result |
|---|---|---|
| 105c4 | 034535007115133515008280 | lbu a0,3(a0); c.addi a0,-4; sltiu a0,a0,1; c.jr ra |
| 1094c | 17050000130585c7 | auipc/addi a0 → 105c4 |
| 10956 | eff07fee | jal ra → 1083c |
| 1095a | 2dc1 | c.beqz a0 → 109bc |
| 10be4 | 970600009386069e | auipc/addi a3 → 105c4 |
| 10bf6 | e1b7 | c.j → 10bbe |
| 10bbe | 6ff09fc0 | jal zero → 107c6 |
| 107d6 | 8296 | c.jalr a3 |

The script decodes the listed address-producing/control instructions and pins the other bytes; it does not decode every instruction in the table. The branches establish static instruction targets, not reachability or complete call graph.

## Limited proposal, not implemented

A candidate replacement would remove exactly the old 105c4 definition from this compilation unit and provide a separate definition, for example `uint32_t tsl9_feature_state_records_provider_105c4(const volatile uint8_t *p) { return p[3] == 4; }`, subject to proving compatible declarations and semantics for every caller. Do not keep the existing noreturn/void declaration for the replacement. Do not insert a wrapper, retain a second definition, or change either caller. This C expression proposes one volatile read and 0/1 result, but compiler output and ABI have not been demonstrated equivalent.

The preceding 105c0 compressed relocation and following 105d0 region remain asm-port regions. Splitting changes function sections, symbol ownership, potential padding and ordering: preserve 105c4 at 0x105c4 and 105d0 at 0x105d0, verify all neighboring bytes, RVC and ABI/register/stack properties under actual flags and link placement; C source alone cannot guarantee these. The two PC-relative HI20/LO12 pairs must continue to resolve to the unique symbol, and all adjacent relocation entries must remain exact.

Both `src/source-manifest.json` and `src/source-build-manifest.json` pin the old translation-unit digest. A real split requires a new origin and provenance, updated curated inventory and native-unit metadata/spec, a separate build profile where appropriate, and regenerated derived manifest under existing constraints. `scripts/verify-curated-source.py` checks full inventory, exact origin adaptations, native-unit provenance and ET_REL facts; `scripts/generate-source-build-manifest.py` derives build profiles and enforces exact inventory counts. These scripts were inspected as text only. Their guards must not be weakened: any approved change must replace exact expected evidence and update counts narrowly, preserving all unrelated checks. No formal source/spec/manifest/generated-script snapshots or concrete exact delta were completed here.

## Explicit gaps

All caller prototypes and aliases; complete ET_REL relocation and native build records; contiguous final code/layout and register ABI; and origin/provenance of a proposed new unit are unproved. Formal pinned snapshots and exact metadata/guard delta remain to be established. The in-memory mutation checks reject modified anchor, appended duplicate reference and appended alias by the whole-source hash; they do not prove semantic alias detection or test actual ordinary guards. This experiment cannot authorize integration.

Run `python probe.py` and `python -O probe.py` from any directory. Expected result is `static_checks_passed: true`, `passed: false`, exit 1 in both modes. Unexpected mismatch is also exit 1 with `static_checks_passed: false`.
