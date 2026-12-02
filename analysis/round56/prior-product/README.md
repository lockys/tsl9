# re-tsl9

以C11/C++17 freestanding原生碼逐步重建TSL9。R55補上服務事件、狀態選擇與排程支援，接回112BE與196B0兩個既有註冊入口。**尚無可在原硬體啟動或經原藍牙OTA燒錄的BIN**；來源仍為server V4.1.00，並非原機V4.1.60 dump。

- [本輪C/C++來源](experiments/tsl9-contract-model/src/target_ble_service_events.c)、[介面](experiments/tsl9-contract-model/src/target_ble_service_events.h)。
- [R55分析與驗證](analysis/round55/README.md)、[原機/BIN條件](analysis/round55/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[實際目的地檢查](verification-local.json)。
- 25物件ET_REL兩語整合通過：254實體函式/280名稱、53public+26hidden/120UND/878relocation/441B RO；尚需完整下游、layout/ROM/IRQ/stack/硬體與BOOT接受證據。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-service-events-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-service-events-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

新增7函式共352指令/992B、12條JAL、22組HI/LO。C/C++檔承載原RV32暫存器入口與架構相關指令；宣告不等於portable host-call或已驗證實體ABI。保留原mask優先、fresh讀取、raw回傳及排程/釋放順序。

1950C共用既有完整6B本體。原247實體/272名稱/25aliases/441B RO、向量與IRQ契約保持；原24個component中23個raw SHA不變，另1個只增加共體alias。15378與13156/13CC8維持未解析依賴。

全程離線，未執行或模擬target、未連線硬體。原始Runtime/BOOT分析輸入仍保留；它們不是本專案產出的重建BIN。[R54封存](analysis/round54/README.md)保持。
