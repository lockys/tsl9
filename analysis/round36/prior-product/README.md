# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R35 新增完整 CAN 接收中斷／擷取／slot producer，以及計時器中斷／時鐘／停止輔助鏈，將兩個剩餘向量目標接到實際原生函式。**仍沒有可原機啟動或藍牙刷寫的 BIN**；來源是 server V4.1.00，不是原機 V4.1.60 dump。

- [原生 CAN／Timer](experiments/tsl9-contract-model/src/target_peripherals.c)／[介面](experiments/tsl9-contract-model/src/target_peripherals.h)：6 個完整函式、263 條／810B；19 組 SRAM PC 相對參照及 8 個直接呼叫保留實際重定位。兩個原始 C.JAL 保持 2B。
- [向量](experiments/tsl9-contract-model/src/target_vectors.c)的 62 個非零項目均接到已定義函式。這只證明觀察表的軟體綁定，不是硬體 IRQ 或整機功能驗證。
- [本輪報告](analysis/round35/README.md)、[原機條件](analysis/round35/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

C／C++ 原生週邊 ET_REL 各4,144B，2 個公開定義／2 個 SRAM 配置 UND／46 reloc；六物件 platform 為18,616／18,736B，13 個公開定義／9 個配置 UND／134 reloc，無 writable allocated section。兩個新 SRAM 符號必須由最終共享配置證明，沒有分配假的 RAM 來解除依賴。原有74個函式另作保存核對。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-peripherals-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-peripherals-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

原始 CAN raw DLC／extended StdID、Timer signed DIV／fresh reads／callback 條件如實保留，不表示已證明輸入安全。ROM[0x4004C／0x40068／0x4007C]、硬體自動 context、完整共享 SRAM、Runtime entry、整機功能與 OTA 仍未驗證。全程無網路、原 BIN 執行／模擬、BLE／CAN／UART／Flash 或刷寫。[R34 封存](analysis/round34/README.md)保留。
