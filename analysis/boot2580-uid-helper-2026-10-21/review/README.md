# Independent selected UID-helper review

The reviewer compares the two fixed helper bodies with the current readable C/C++ contract. An independent raw-slice check covers all 48 instructions / 122 bytes at1C4A..1CC4 in the original selected BOOT. The source checker additionally rejects 24 raw mutations. This is static source evidence; neither original ISA nor resident code is executed.

Independent C11/C++17 harnesses pass 8 groups / 577 checks each. The cases deliberately make output overlap saved RA, alter SP/S0/S1/S2 after copy1, distinguish the order of fresh slot reads and register restores, and change inner/outer return routes. A return with only bit0 unknown becomes known after JR normalization, while another unknown target bit stops. A changed outer RET route is exposed as TRANSFER and does not deliver an invented scalar match to the command caller. Budget0/1/2 cases verify partial SP/save/link effects and bridge SP synchronization. The synthetic byte provider derives test values from numeric source offsets; it reads no device identifier.

The first slot load occurs after SP-16 and the S1 save, before S0/S2/RA saves. Copy1 normal return is conditional on its provider. Source2 uses then-live S0 before restoring S0, slot2 uses live S1 before restoring S1, and destination2 uses live S2 before restoring S2. Restored frame RA becomes the tail continuation. Standalone build exposes that route; compare requires1C94 before reading input, and the command bridge separately requires22AE/22DC on return. A provider's RETURNED declaration is a stated external continuation contract, not proof of original ROM behavior.

Length mismatch returns raw1 without a frame or copy. Length14 builds into the comparison frame, reads incoming first and expected second, and preserves first mismatch, partial-known branch boundaries and fresh epilogue loads. Frame aliases and modified routes remain observable. HALT/TRANSFER/budget stops retain admitted prefix effects and do not silently resume. Host activation reset preserves register/memory state. No numeric address becomes a host pointer or general CPU-state execution interface.

`review.json` pins the final parent receipts, all six model files, proof/command inputs, compiler identities and actual x64 PE executables. The final parent tests pass 6 groups / 817 checks per language. The separate command-composition harness is a different evidence source; these own tests exercise the public helper/bridge API with synthetic providers.

Replay from W:

```powershell
& apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/review/run-own.ps1
& apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/review/run-own.ps1 -Cpp
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/review/audit.py --check
```

The build commands create new own host artifacts in this scope. The audit is read-only and verifies the pinned reviewed builds and seal. Historical receipt paths retain W and require explicit handling after relocation. Actual copy/return ABI, identifier source stability, physical stack/IRQ, resident identity and OTA acceptance remain unknown. No real UID, packet, network or hardware operation occurs. ROOT, D, parent production source and prior seals are unchanged.
