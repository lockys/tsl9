# ID2966 callback-bodies evidence

本輪依四條已知wrapper的條件consumer證據，捕獲F4D0／F578共352B／115條指令。保留兩個canonical NOTYPE0地址，另有兩個FUNC body helpers；三個callee均重用existing real storage，沒有新增RAM、data、finite domain或unknown indirect。

`triage/`封存actual incoming、raw／r2 CFG及old547 overlap／provider contracts；`materialized-review/`封存62用途／98HI-ownLOW、四條conditional callback chains與17／17／53 per-pointer erratum；`native/`封存C11／C++17來源、plan／CFG、actual ELF及每語言12個反例；`integration-review/`獨立核對整合與完整保留。Producer scopes停止寫入後才交付。

ROOT receipt（相對workspace）：`experiments/tsl9-v4160-startup/build/table-extension-c0d5de329b174882b7261bdce816e4ab/verification.json`，SHA256 `d4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8`。整合53250B code、3008B RO、549allocations、6302RELA；strict仍拒絕61UND＝ROMdirect1＋60materialized-only，無可燒錄BIN。

四條已知路徑的callback用途不是任意a5／ABI驗收；17／17／53不是全生命週期bound。完整結果見[CALLBACK-BODIES.md](../../experiments/tsl9-v4160-startup/CALLBACK-BODIES.md)，另見[REPLAY-NOTES.md](REPLAY-NOTES.md)與[NEXT-WORK.md](NEXT-WORK.md)。
