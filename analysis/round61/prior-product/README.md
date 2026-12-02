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
