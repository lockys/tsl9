# Independent APK Tx host-model review

PASS, no blocking findings. This review compares the current seven model files against the sealed 21 original source excerpts. It reads the two final parent receipts, all seven source pins, 26 input pins per receipt, compiler identities and actual x64 PE executables. The final parent runs each passed 15 groups / 131 checks; the older 128-check receipts are historical.

Two independently compiled C11/C++17 harnesses each passed 8 groups / 268063 checks. They cover all 256 command values across five payload sizes, checksum/length bytes, copied chunk snapshots, live transport updates, disconnect/callback ordering, queue replacement, undefined submissions, UID lengths 0..32, nonprogress trace termination and own preflight boundaries. They execute only synthetic host C/C++ code. Adversarial callback sequences check the exposed transition functions; they do not prove that a real SDK could produce every such sequence.

The implementation preserves shared state and stale callback effects. A success advances the index before checking the connection; true callbacks reset retryCount only while connected. A failure checks the connection before incrementing retryCount and resends only below 10. A failed callback beyond the current queue has an undefined value observation, whose SDK outcome remains unknown. IDs and write mode remain live while chunks retain their original MTU snapshot. No generation filter or per-transfer queue is added.

`stalled` is a host-only stop marker for the nonprogressing original splice loop. The sender's begin/success/failure calls stop producing source effects after this boundary; `at_init` starts a new independent scenario. It does not represent original APK recovery. Likewise NULL/capacity/domain/counter limits and nonalias requirements are explicit host boundaries. Initializers require a valid state pointer. A short existing byte array gives 14 zero bytes in the UID helper; an absent object is a domain boundary.

Returned byte/string views are borrowed. An observer must copy them at submission to retain the old write while shared backing storage is reused. The model does not promise original ArrayBuffer lifetime to its host pointers. `AT_IDLE` means no next API submission at that selected event, not transfer completion. `AT_WRITE` observes a synthetic SDK-call boundary, not a peripheral acknowledgement or flash success. Exceptions, callback provenance, allocation failure and BLE scheduling remain external.

Replay from W:

```powershell
& apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/tx-review/run-own.ps1
& apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/tx-review/run-own.ps1 -Cpp
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/tx-review/audit.py --check
```

The first two commands create new synthetic-host build directories in this review scope. The last command is read-only and rechecks the pinned reviewed receipts and source chain. Paths in historical receipts retain W; moving the archive needs explicit replay path handling. No original JS, target firmware, BLE, network or hardware was executed. This host library is not an original firmware build or evidence of OTA compatibility. ROOT, D, model production files and prior seals were not modified.
