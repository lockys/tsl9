# Independent reference-copy model review

PASS, no blocking findings. The reviewer independently matches all 18 instructions / 58 bytes to the retained carrier SHA133d3705... and verifies the source-to-conditional-RAM coordinates. The source gate replays 23 raw operand mutations. The two final parent C11/C++17 receipts each pass 5 groups / 772 checks; seven current model files, twelve input files, compiler identities and actual x64 PE executable bytes are pinned and reread.

Independent C11/C++17 harnesses each pass 9 groups / 583 checks with `/W4 /WX`. They test all null/zero paths after MMIO clear/FENCE; forward overlap in both directions; failed stores that already changed memory; pre-store index advancement; unknown guard/count/data masks; full32-bit length and pointer wrap; rawRA/RET normalization; restore/RET nonreturns; and bridge binding failures. They also compile the actual existing UID helper and connect its copy callback to `rp_uid_copy` over one synthetic memory store. An output overlapping saved RA changes the subsequently restored tail route; a partially effective stopped copy retains UB's incomplete frame state. No device identifier is read.

The initial own harness builds stopped on a signed/unsigned assertion warning under `/WX`. Only that review assertion was corrected; failed compiler logs remain archived. The final two own receipts are the passing 9/583 runs. Parent production code was not changed.

The reviewed model preserves MMIO save/zero/FENCE before guards, forward fresh byte reads, destination computation before index increment and store after increment. Length is a u32 value. It does not substitute `memmove`, take a snapshot or narrow count to16 bits. Ambiguous control data stops after the established prefix. Partial saved MMIO/data masks remain explicit. There is no finally cleanup on HALT, TRANSFER or budget stop. A store may have happened even when its provider did not return; `stores_returned` records normal callbacks only. Result is the incoming destination, not a boolean success.

The explicit reference profile and known normalized target are required by the two bridges. The UID bridge leaves caller registers intact while shared stores may change frame words later restored by UB. The BOOT bridge states continuation2260. RET and memory/FENCE effects remain provider assumptions; accepting a partial target does not prove physical return control. The candidate RAM mapping is conditional on initializer effects and does not resolve the documented missing source word in the second initializer. This profile is not an actual-device identification or a substitute for another retained ROM profile.

Replay from W:

```powershell
& apk-analysis/tsl9-resident-copy-reference-2026-10-21/review/run-own.ps1
& apk-analysis/tsl9-resident-copy-reference-2026-10-21/review/run-own.ps1 -Cpp
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-resident-copy-reference-2026-10-21/review/audit.py --check
```

The build commands create new synthetic-host builds only in this scope. The audit is read-only and checks the pinned reviewed receipts/source proof/seal. Historical receipts retain W paths and need explicit handling after relocation. No original ISA, resident, network, BLE or hardware was executed. No actual UID/packet, native BIN or OTA-ready result is produced. ROOT, D, parent source and old seals remain unchanged.
