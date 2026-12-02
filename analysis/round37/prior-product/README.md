# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R36 接上真正 Runtime 入口、主迴圈、初始化呼叫順序、核心時鐘更新與 EXTI／CAN 消費者，共6個完整本體（226條／668B）。**尚無可原機啟動或藍牙燒錄的 BIN**；來源為 server V4.1.00，不是原機 V4.1.60 dump。

- [Runtime C](experiments/tsl9-contract-model/src/target_runtime_entry.c)／[介面](experiments/tsl9-contract-model/src/target_runtime_entry.h)：定義原本未解析的 __tsl9_runtime_entry；保留排程 RAM callback→EXTI→CAN→watchdog 的原循環，及14個初始化calls＋tail順序。
- clock update保留每次 fresh MMIO、GP+64 lookup與GP+112共享clock的原始效果；CAN producer／consumer共用明確 __tsl9_can_rx_slots。
- [本輪報告](analysis/round36/README.md)、[原機條件](analysis/round36/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

C／C++ Runtime unit各4,224B（1公開定義／23UND／31reloc）；七物件platform為21,980／22,100B（14公開定義／30UND／165reloc），無 writable allocated section。原80個函式另外核對保存。30項依賴包含8個layout/data及22個尚未移植的實際callee；原先單一Runtime入口已展開，不能把舊9符號當成只剩9項工作。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-runtime-entry-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-runtime-entry-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

原data/BSS範圍涵蓋CAN／Timer只證明原配置；新資料內pointer relocation／lookup內容／alias／初始化仍待證。ROM、RAM callback、IRQ CSR／stack、所有callee功能、最終link及OTA均未驗證。全程離線，不執行原碼／IRQ、不做模擬或BLE／CAN／UART／Flash。[R35封存](analysis/round35/README.md)保留。
