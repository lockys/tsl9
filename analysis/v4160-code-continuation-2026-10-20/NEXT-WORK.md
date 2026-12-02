# 原機BIN目標的下一步

完整goal仍為C/C++必要功能與原機執行層，以及經證明可由原BLE OTA寫入原硬體的BIN。本輪有限指令表示不取代該目標。

1. 從最新actual ELF的direct-control RELA重新選下一批缺失入口。目前36個ordinary direct-control UND加ROM40000；先證明真指令邊界、CFG可達範圍與舊storage／共享尾段關係，再加真provider。仍要以引用用途分類，不按名字猜函式或資料。
2. 24個尚只有materialized用途的身份須逐個追使用者和所需extent，保留原NOTYPE身份。1AAE8不能只靠正常reset與已知mod7 writer宣稱lifetime invariant；仍需完整writer／alias／ROM副作用與啟動順序證據，不能補744B缺口或借其他版本。
3. 已證8520兩個有限local computed domains仍可沿用，其他間接call／tail的target、ABI與callback生命週期仍需閉合。先前12B24的34B與14D2E的1864B holes不因本輪前進而自動成為可配置程式。
4. MCU／PCB印字目前無法讀取；BOOT、resident ROM、physical memory／stack、IRQ與原OTA封裝／驗收尚無充分實際證據。不能將候選晶片、opcode、原數字witness、host模型或靜態編譯成功當成原機相容性。

維持離線，不執行／模擬RV32，不刷寫、不猜stub或ROM實作。未達全部gate前，保持target_ready／native_bin／ota_verified=false。
