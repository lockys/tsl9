# re-tsl9

以 C11/C++17 逐步重建 TSL9。R57 延伸既有 C 記憶體解析器，加入 GP、位址範圍與指標來源的離線核對，並可用 C++17 編譯。**尚無可在原硬體啟動或經原藍牙 OTA 燒錄的重建 BIN**；固定輸入為 server V4.1.00，並非原機 V4.1.60 dump。

- [本輪 C/C++ 解析器](experiments/tsl9-contract-model/src/runtime_memory_layout.c)、[介面](experiments/tsl9-contract-model/src/runtime_memory_layout.h)、[測試](experiments/tsl9-contract-model/tests/test_runtime_memory_layout.c)。
- [R57 證據與驗證](analysis/round57/README.md)、[原機/BIN 尚缺條件](analysis/round57/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地實際檢查](verification-local.json)。
- 原生執行層沿用 R56：26 個 ET_REL 物件、258 實體函式、55 public／27 hidden／118 UND／886 relocation／441B RO。本輪沒有新增原生函式、配置 RAM 或產生 ET_EXEC。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

兩語 host 各 2,540 檢查：262 舊檢查、68 手寫 witness 反例／邊界與 130 筆實際 GP 引用的 2,210 檢查。執行內容只有整數 metadata 解析與測試，未執行或模擬任何原始／重建韌體；這些數字不能換算為 BIN 完成率。原生 C/C++ 檔保留 RV32 架構指令與暫存器入口，仍未證實體 ABI。

Runtime／BOOT 原初始化範圍不能互換。GP384、RAM0、RAM4 雖有指標讀取，來源與建立時序仍缺證；RAM8 只是歷史合成測試。C91C 的 raw 52 是 ROM 引數，尚非已證明的 52-byte 寫入範圍。RML_OK 僅代表 metadata 一致，不能證明配置、ROM 語義、provider、可啟動或 OTA 接受。

全程離線，未接觸硬體／BLE／CAN／Flash。原 Runtime／BOOT 輸入不是本專案產出的重建 BIN；[R56 原生重建封存](analysis/round56/README.md)與更早證據保持。
