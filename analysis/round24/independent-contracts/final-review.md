# R24 independent final review

**PASS for the bounded reconstructed action port, same-RAM adapter, declared callback routes, and freestanding object compilation. No open code finding.** This is not a native firmware/OTA or physical-behavior approval. Source identities, exact executable/object hashes, commands and limitations are in [final-review.json](final-review.json) and the linked run receipts.

## Source review and resolved finding

Reviewed `dnd_actions.c/.h`, its `general_helpers.c/.h` adapter, `ram_bridge.c` recognition/dispatch changes and `test_dnd_actions.c` against the independently derived [contracts](README.md). The fresh [audit receipt](audit-final.json) confirms 17 selected native intervals / 497 instructions against original bytes, canonical listing and frozen R20/R21 evidence. Original runtime SHA-256 remains `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`.

**F1, resolved:** when B57E's implemented16F4A stopped at an inner primitive, the first adapter replaced the actual instruction with outer native-call boundary B594. My independently executed [pre-fix receipt](probe-red-c.json) reproduced the public regression's two failures at its expected16F80 boundary; it did not yet execute my additional probes. The main agent also preserved its own pre-fix public RED. The fix retains existing nonreturned GH boundaries and records `last_request.callsite` for nested16F4A TRANSFER when the underlying helper had no boundary. The freestanding module correctly retains B594 for an opaque native provider it cannot inspect. Current independent probes establish HALT and TRANSFER boundary preservation at **16F80,16FBC and16FD4**, with prior mutations retained and BF0C untouched.

The final reviewed `general_helpers.c` SHA-256 is `e797ddb11fdff2caf3c0bf419cd701acb3c02af19ed8f2b2c5e655f338438d2f`; `dnd_actions.c` is `3242bac7c4d5a4ee7ef2f348b0bed223ec34763548c72d7018f332068c606724`; `ram_bridge.c` is `10cb5300f2a94a314fc082eb4a087bacc5c3ee53c4745e3f95d70a231e1bfe80`. Every verifier checked source/header identity before/after execution. A separate final check matched **35 files** to the final probe snapshot; C/C++ probe snapshots matched exactly. No product or frozen-evidence file was edited by this reviewer.

## Contracts verified

- A212 saves its original raw32 argument and selector, executes8214(2) before raw-zero testing, and reloads config for the later gate. A128/provider changes do not redispatch mode or reload the saved selector. Wrapping multiply1000 remains unsigned.
- A128 preserves priority, count-admission and countdown order; gp187's store precedes config reads. cfg4's high2 and cfg9's low2 determine state as documented. After ROM56 returns, gp188/gp182 are read live; q bit0 overwrites gp186, and provider-mutated gp187 remains. State-byte nonzero tests do not collapse to bit0.
- Consumed masks are preserved: cfg high/low fields, gp184 mask03, ROM56 mask01, and9E94 gp354 mask01.9EE2 deliberately uses a full-byte gp354 zero test. Unknown discarded timer scalars may accompany RETURNED; unknown consumed random bit or missing provider stops without later writes.
- B57E's low8 range check and fullword unsigned conditional differ correctly. It executes16F4A before9EE2;9EE2 clears gp180, reads fresh configuration/observation state and may schedule9E94. BF0C commits only afterward. A schedule failure retains the earlier clear/provider prefix.
- 9E94 inverts gp354 bit0, rather than testing the entire byte for zero. Actual reconstructed registry dispatch reaches9E94 and1049A, clears mode-zero slots before invocation, and preserves the callback effects in the shared model RAM. Existing suite coverage also dispatches9E8E and reaches actual A212/A128 from170E2.
- The new ten-entry public module recognizes81DE,9E8E,9E94,9EE2,A128,A20E,A212,B574,B57E,10692. **CEBA is a parameter-bound(3,1,0) four-store prefix inside A128, not a generic new three-argument public entry.**1049A remains the already implemented GH cleanup/cancel body.

The implementation plan's earlier provider-override wording was corrected and independently read back: the host core always executes reconstructed A212 internally, with declared primitives external. No open documentation finding remains from that wording.

## Executed verification

All tests execute rebuilt host programs with synthetic data/providers. The additional harness includes the unchanged current public suite, then runs its separate independent groups; do not add the included public checks twice.

| Execution | C11 | C++17 | Receipts |
|---|---:|---:|---|
| Exact `verify-dnd-actions.ps1` command |13 groups /10,946 checks /0 failures|13 /10,946 /0|[C](actions-final-c.json),[C++](actions-final-cpp.json)|
| Additional independent probes |4 groups /4,707 checks /0 failures|4 /4,707 /0|[C](probe-final-c.json),[C++](probe-final-cpp.json)|
| Fresh static audit |17 intervals /497 instructions /PASS|same evidence|[audit](audit-final.json)|

Host compiler: MSVC14.44.35207, `/W4 /WX /Od`, `/std:c11` or `/std:c++17`. Direct suite stdout SHA-256 is `496244d01331cfbc4c29a5d388596fdbba3eae691db72c61459a06309dca8d6e` in both modes. Final probe executable SHA-256 is `ab2a9654cac7e9a54a9e05d6b865fcfa8a612e360de31d7a14a848b9e6e1cb9c` for C and `48fdfe3dc02f18713aac56f312396103f6a1474dc7c0c29822b675b499922248` for C++.

Additional domains: all256 low bytes times four upper-word patterns for B57E, all256 gp354 byte values with only bit0 known for9E94, actual16F4A provider mutations before9EE2, nested primitive HALT/TRANSFER at three inner sites, saved mode/selector across random-provider mutations, random-provider writes overridden/preserved at their actual order, missing freestanding callbacks, and real registry delivery of9E94/1049A.

## Freestanding native objects

I separately ran `verify-dnd-native.ps1` with and without `-Cpp`. Both build the exact reviewed `dnd_actions.c` using installed NDK LLVM, `riscv32-unknown-elf`, `rv32imac`, `ilp32`, freestanding/no-builtins/no-relax, warnings as errors.

| Object | Bytes | SHA-256 | Receipt |
|---|---:|---|---|
|C11|3832|`56d79f18e094dec866bd797e1f10f59126c9323efb511462ff6a53fc8cc66150`|[C](native-c.json)|
|C++17|4016|`5df590e7e34660920de2812b7d4245c17b6870e28187bcad68d8c6403c775f9a`|[C++](native-cpp.json)|

Both are ELF32 little-endian RISC-V **ET_REL**, entry0, ELF flags1, with C ABI exports `da_init`, `da_recognizes`, `da_run`, zero undefined symbols, zero writable allocated sections and zero relocations. The backend uses supplied function pointers: absence of undefined linker symbols does **not** establish that its external RAM/ROM/scheduler contracts are implemented for any physical target. These are relocatable objects, not a linked image or native BIN.

## Limits

The updated19-group core suite and broader regression results reported by the main agent were not independently rerun or credited here. No original BIN was executed/emulated, no network or package installation occurred, and no hardware/BLE/CAN/Flash operation was performed. External ROM behavior, unported frame consumers, real cadence and physical effects remain explicit boundaries. Startup/linker/IRQ/device ABI and OTA acceptance/recovery are unverified; this review does not select a hybrid or full-native strategy or establish board identity.
