# TSL9 C/C++ 重建：R61

目標仍是原硬體能啟動、並相容原藍牙 OTA 的 BIN；目前尚未達成。本輪更新已選事件相依函式的 C11/C++17 freestanding 實作，以 C/C++ 檔案中的 RV32/RVC inline assembly 保留原暫存器與指令語意。這些是 ET_REL 靜態比對成果，沒有最終可燒錄映像。

新增 8 個函式、1,252B／442 指令：8386、10BDC、10CFE、10D2E、17DFA、94E6，以及內部 10AF6、17D52。四個 strong hidden alias 共用舊本體，不複製 timer／settings／BLE queue 函式。整合平台有 30 components、283 physical bodies、322 FUNC names、66 public exports、39 hidden aliases、138 個明確未解符號。舊 275 本體／310 名稱、441B readonly 內容與82向量紀錄完整保留。

本輪 C 與 C++ 共560項 native body/entry 比對通過；這是當前檢查集合，不是可燒錄完成百分比，也不和先前輪次加總。兩語 host memory checker 各2540 checks／0 failures，仍採凍結130列 R56-source fixture；新增函式沒有增加該 fixture 的語意涵蓋。

- [本輪分析與限制](analysis/round61/README.md)
- [本輪交付憑據](analysis/round61-delivery.json)
- [新增 C 原碼](experiments/tsl9-contract-model/src/target_ble_event_helpers.c)
- [單元靜態比對](experiments/tsl9-contract-model/verify-target-ble-event-helpers-native.ps1)
- [本機驗證結果](verification-local.json)

硬體晶片／PCB、resident ROM、RAM8初始化、指標配置與回呼 ABI、IRQ、最終配置及原 OTA 完整相容性仍待證明。17D52 的遞迴保留16B框架，未證終止或堆疊上限。來源仍為伺服器 V4.1.00 映像，並非截圖 V4.1.60 的實機 dump。全程離線，沒有執行 firmware、連線硬體或燒錄。

以下保留舊輪次記錄，舊數字以其輪次為準。

# re-tsl9

以C11／C++17 freestanding重建TSL9，原register entry使用RV32 inline assembly。R60補上11844完整藍牙事件handler，2884B／915指令。**尚無可在原硬體啟動或經原藍牙OTA燒錄的重建BIN**；固定來源為server V4.1.00，非原機V4.1.60。

[來源](experiments/tsl9-contract-model/src/target_ble_event_handler.c)／[介面](experiments/tsl9-contract-model/src/target_ble_event_handler.h)／[驗證器](experiments/tsl9-contract-model/verify-target-ble-event-handler-native.ps1)／[本輪證據](analysis/round60/README.md)／[原機缺口](analysis/round60/native-target-status.md)／[功能盤點](FEATURE-COVERAGE.md)／[交付驗證](verification-local.json)。

原事件優先8000→2→4→8→16→1，處理單一分支返回，保留完整32-bit raw flags XOR remainder；沒有最終u16截位。46組HI/LO（36I/10S）、15JAL與32fresh indirectcalls保留。

共用兩個既有服務本體、既有scheduler alias與三個既有RAM symbol。17個Flash內容、5個直接callee、94E6 callback本體保持真依賴，沒有猜內容、最小配置或dummy。29物件、275實體／310名稱、60public／35hidden、142UND／1028reloc；舊274實體與82vector保持。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-event-handler-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-event-handler-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-service-events-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

兩語unit各8108B ET_REL；platform109680／109800B。host各2540checks／0failure、60current native guards、50frozen全檔＋3完整source prefixes；130row fixture仍為R56來源子集。

仍缺MCU/PCB/ROM身分、RAMJT建立與ROM/IRQ ABI、V4.1.60差異、layout/stack、完整依賴、final image及BOOT/OTA證據。全程離線，無韌體執行/模擬、硬體或Flash，目標active。
