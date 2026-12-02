# re-tsl9

以 C11/C++17 freestanding 程式逐步重建 TSL9。R58 新增原 HAL 初始化19736與 AHB clock helper18E5A，保留原 GP／暫存器 ABI 所需的 RV32 inline assembly。**尚無可在原硬體啟動或經原藍牙 OTA 燒錄的重建 BIN**；固定輸入仍為 server V4.1.00，並非原機 V4.1.60 dump。

- [本輪原生 C/C++ 來源](experiments/tsl9-contract-model/src/target_ble_hal_init.c)、[介面](experiments/tsl9-contract-model/src/target_ble_hal_init.h)、[原生驗證器](experiments/tsl9-contract-model/verify-target-ble-hal-init-native.ps1)。
- [R58 分析與證據](analysis/round58/README.md)、[原機/BIN 尚缺條件](analysis/round58/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[實際交付位置檢查](verification-local.json)。
- 新確認原19740將從RAM8讀出的32-bit值寫入GP+384。這補上cache寫入來源；RAM8自身建立者、值與可呼叫性仍未證。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-init-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-init-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

338B／118指令、2條JAL及6組HI/LO兩語核對通過。三個原失敗停留迴圈、96B frame、6-byte外部結果複製、ROM/MMIO fresh讀取與IRQ啟用順序保持；身份reader18CAA、版本內容及三個callback本體仍opaque。

27物件ET_REL，260實體／287函式名稱、56 public／27 hidden／123 UND／900 relocation／441B RO。舊258函式、26 raw objects、RO與82筆vector紀錄保持。UND由118升123，是原19736展開後新增六個真實依賴、消除原入口一個依賴的結果；沒有dummy或猜測地址綁定。

記憶體host工具仍各2,540檢查；130-row fixture保留其R56來源身分，新R58 binding另核56個當前原生來源／腳本，並核原53個C/H未變。這些host與靜態結果不能當成BIN完成率或原機驗證。

全程離線：只執行compiler與整數metadata host tests，未執行／模擬韌體或接觸BLE/CAN/Flash。原Runtime／BOOT輸入不是本專案新產出的BIN。[R57封存](analysis/round57/README.md)與更早成果保持。
