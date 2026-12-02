# NV write call contract: offline C/C++ component

[繁體中文](README.md) · [English](readme.en.md)

This round repairs two measured missing A1 compiler clobbers on quarter's calls to unlock and erase. Algorithms and prior sealed inputs remain unchanged. The new profile is `experiments/tsl9-nv-write-call-contract`.

## Confirmed

- [Implementation](implementation/README.md): actual C11/C++17 compilation at the current project root; eight genuine functions, 394 bytes, 148 instructions. Both missing declarations are repaired; every function's machine code still equals the previous profile.
- [Independent object review](native-review/README.md): actual objects and LLVM IR establish the five callees' written registers and their call constraints. Each language passes ten negative controls. UND=0, RELA=10, global ABS=0.
- [Component link](component/README.md): real ld.lld linking and ELF readback resolve five JAL and five CALL_PLT relocations to genuine C definitions. UND, remaining relocations and ABS providers are zero; seven malformed-ELF controls also pass.
- [Original caller](caller-review/README.md): actual rereading covers 602 bytes/221 rows from the original firmware and 1744 bytes/626 rows from two candidate resident images. With normal returns, explicit callback binding, the same GP and no adverse aliases, known A1..A5 differences are overwritten before the next unreviewed call.

Both linked code hashes are `bc6c4438642ee15072836bb30b7e97fdff168b1c49bda5fe9ce9fdde58283aca`. This identifies offline component code only.

## Local artifact evidence

Paths below are relative to the project root. They are local build outputs, not source files that must be committed:

- `experiments/tsl9-nv-write-call-contract/build/canonical-20261022-root1/{c,cpp}/verification.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-native-review-root1/{c,cpp}.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-component-20261022-root1/{c,cpp}/verification.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-driver-20261022-root1/`

Old working-directory receipts were not rewritten. New objects, links and independent review receipts were produced at the current root. Each child directory provides a portable CLI; actual-artifact replay requires explicit existing receipts.

## Replay entry point

```sh
python3 CASE/check.py --project-root ROOT
python3 CASE/check.py --project-root ROOT --native-build-root NATIVE --review-root REVIEW --component-build-root COMPONENT --firmware FW --candidate-root CANDIDATES
```

CASE is this directory; use absolute input paths. Default mode checks four frozen metadata scopes. Supplying all five artifact inputs additionally reads two native receipts, two independent reviews, two components and the actual caller sources: seven checks. It does not recompile or relink. The parent seal pins all four child seals and the parent documentation/entry points; passing these checks is not a complete behavior or hardware test.

## Unresolved and next work

The original write's 32-byte frame and fresh source reload still differ from the new 16-byte frame and S0-held source. Timer exit registers, fault/IRQ/asynchronous observations, private frame residue, unknown callers, installed ROM and physical memory ownership remain unproved.

The sealed caller review stops at App `19AF8 -> 19106`. Later offline reading shows that leaf conditionally modifies the word at `0x40021014`, and App finally returns through its saved RA at `19B14`. A [new C/C++ leaf](../../experiments/tsl9-init-mask/readme.en.md) has separate complete 30-byte equality evidence. That later work was not added to the sealed caller checker and does not enlarge its pass scope.

No new firmware BIN was produced. There was no native, MMIO, CPU/ISA/ESIL, hardware or network execution. Rebuilt firmware has not been successfully flashed. VMA zero and entry offset 322 do not establish free Flash or OTA compatibility.
