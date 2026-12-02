# re-tsl9

以C11/C++17 freestanding原生碼逐步重建TSL9。R56接回13156與13CC8兩個排程回呼及其完整小型支援閉包，未解符號由120降為118。**尚無可在原硬體啟動或經原藍牙OTA燒錄的BIN**；來源仍為server V4.1.00，並非原機V4.1.60 dump。

- [本輪C/C++來源](experiments/tsl9-contract-model/src/target_ble_queue_callbacks.c)、[介面](experiments/tsl9-contract-model/src/target_ble_queue_callbacks.h)。
- [R56分析與驗證](analysis/round56/README.md)、[原機/BIN條件](analysis/round56/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地檢查](verification-local.json)。
- 26物件ET_REL兩語整合通過：55public+27hidden/118UND/886relocation/441B RO；仍需完整下游、layout/ROM/IRQ/stack/硬體與BOOT接受證據。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-queue-callbacks-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-queue-callbacks-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

新增4函式共105指令/258B、4條JAL與2組HI/LO；8CFA共用既有280B本體。C/C++檔承載原RV32暫存器入口與架構相關指令，宣告不構成portable host-call或已驗證的實體ABI。保留13156 incoming raw a0、兩slot fresh讀取、原ROM/回傳及釋放順序，未新增資料配置或dummy。

全程離線，未執行或模擬target、未連線硬體。原始Runtime/BOOT分析輸入仍保留；它們不是本專案產出的重建BIN。[R55封存](analysis/round55/README.md)保持。
