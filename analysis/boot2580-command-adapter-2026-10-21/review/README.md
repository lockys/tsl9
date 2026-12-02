# Independent selected BOOT command review

PASS, no blocking findings. The current eight model files match the two final C11/C++17 receipts, each 11 groups / 5515 checks. The reviewer reread all model/input pins, compiler identities and actual x64 PE host executables. Earlier 5512-check receipts remain historical. The source replay and an independent contiguous raw-byte check bind all 144 instructions / 414 bytes to the selected original BOOT ID2580 image; 18 source mutations are rejected by its source gate.

Independent C11/C++17 harnesses each pass 9 groups / 656 checks. They test low-byte-first header reads with a changing high byte; 32-bit address wrap; partial loaded slot/JALR-bit0 semantics; four delegated program calls before Flash-first/live-source comparison; both S stack reload pairs after SP changes; UID/mode guards; U/E differences; ambiguous conditions; observation-budget/nonreturn prefixes; and the bridge's argument/flow guards. The bridge harness deliberately substitutes a synthetic `fp_program_page` function. It checks `FP_ADDRESS` forwarding without a 256-byte snapshot and does not claim to execute the actual legacy Flash engine. A separate composition harness may provide that evidence.

The model preserves the original command differences. W uses the active/1026/page0..95 guards and silently returns on the first readback mismatch. It loads nominal slot4004C before requesting the loaded indirect target; it does not execute code at4004C or establish memcpy ABI. S saves length and pointer, reloads both before testing UID status, reads mode live, and reloads both again after a normally returned metadata call. Unknown metadata return data is ignored; HALT/TRANSFER is not. U clears active before checking identity and does not inspect mode. E checks active and requests two schedules plus an empty reply without UID, length or completion validation. These are local body contracts, not a claim about every outer route.

Whole-callee providers preserve specified local state on normal return only as a host assumption. They may change numeric GP/SP and synthetic memory; subsequent accesses remain live. Partial-known addresses require a provider justified for that request. Ambiguous guards halt. No numeric target address becomes a host pointer. HALT, TRANSFER and budget boundaries retain previous effects; dispatch does not resume them silently. Budget and attempt counters are observations rather than original firmware retry limits. `body_sp` is after the original 48-byte prologue; original saves/restores, stack validity, return control and complete ABI are outside this adapter.

Replay from W:

```powershell
& apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/review/run-own.ps1
& apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/review/run-own.ps1 -Cpp
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/review/audit.py --check
```

The first two commands create fresh synthetic-host builds within this review scope. The final command rechecks the pinned reviewed builds, source chain and seal without writes. Historical receipts contain W paths; copying the archive alone does not rewrite those paths. No original BIN/ISA execution, emulator, network, BLE or hardware operation occurred. No ROOT, D, parent model file or earlier seal was modified. Synthetic programming/readback/reply requests do not prove physical persistence, installed BOOT, actual UID behavior or OTA compatibility.
