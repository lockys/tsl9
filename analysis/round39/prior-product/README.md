# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R38 補上 GPIO 狀態輸出與其 15 槽排程登記相依鏈，共 7 個完整原生函式、230 條指令／648B。以可讀 RV32 inline assembly 保留原暫存器、ROM 轉移、GP 與 MMIO 次序。**尚無可原機啟動或藍牙燒錄的 BIN**；來源是 server V4.1.00，並非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_scheduler_gpio.c)／[介面](experiments/tsl9-contract-model/src/target_scheduler_gpio.h)：9B2C 初始化及 9B14 gated GPIO toggle，透過真正 9102 排程、9AB0 callback、9A02 與 18CDC 設定、9ACE gate tail 閉合。三種 GPIO 寫入保留 flag 的 fresh read／寫入順序，未賦予免打擾或實體 LED 語義。
- 9102 保留完整 15×12B 槽搜尋、callback/context/mode 更新、四種 opaque ROM 轉移與 RET 之後尾段；兩個 PC pair 明列 `__tsl9_scheduler_slots`，另一個 callback PC pair 連到實際函式。
- [本輪報告](analysis/round38/README.md)、[原機條件](analysis/round38/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地實測](verification-local.json)、[產品清單](export-manifest.json)。

C／C++ unit 各 3056B，2 公開定義／1 UND／10 relocation；九物件 platform 為 25740／25860B，19 公開定義／26 UND／181 relocation，無 writable allocated section。26 UND 是 9 個配置／資料及 17 個尚未移植的實際功能 callee。原 93 函式與向量另核對保存，不能換算為原 BIN 覆蓋率或實機就緒百分比。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-scheduler-gpio-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-scheduler-gpio-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

ROM／scheduler ABI、實體 GPIO 接線／極性、RAM 配置／初始化與 callback producer、MCU／clock、IRQ／stack、全部功能、最終 link／compressed jump range 及 OTA 均未完成。原 BSS 涵蓋 180B 槽區只證明原始清零範圍，未配置新共享資料。全程離線，不執行／模擬原 firmware 或 IRQ，不做 BLE／CAN／UART／Flash。[R37 封存](analysis/round37/README.md)保留。
