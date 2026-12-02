# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 freestanding 重建。R42 補上 RF 初始化、兩個 callback、傳送 producer、重試與完成處理，共 6 個完整函式、213 指令、632B；以可讀 RV32 inline assembly 保留原暫存器、stack、ROM 呼叫與讀寫次序。**目前沒有可在原硬體啟動或以藍牙燒錄的 BIN**。分析來源為 server V4.1.00，尚非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_rf_runtime.c)／[介面](experiments/tsl9-contract-model/src/target_rf_runtime.h)：171C2、17216、1724A、172C2、1730E、173BC 六個完整本體，包含 RET 後尾段。
- [R42 報告](analysis/round42/README.md)、[原機條件](analysis/round42/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[產品清單](export-manifest.json)。
- 173BC 已接上既有 8E82 初始化呼叫；1730E 為實際傳送 API，但其上游 17496 尚未移植，不能宣稱所有傳送入口已串接。

C／C++ 單元各 4336B ET_REL，2 個公開定義、1 UND、52 relocation；十三物件 platform 為 40108／40228B，26 個公開定義、2 hidden alias、37 UND、309 relocation。六個新本體以外，原 129 個實體函式／131 個 FUNC 名稱、十二個舊 raw object hash、向量與全部 353B allocated readonly data 均保持一致。沒有新配置 RAM 或唯讀資料。37 UND 是 16 layout/data、16 directcallee、5 候選 callback 位址，不能換算成剩餘功能數。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-runtime-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-runtime-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

RF state 原位址 2000C79C 僅保留為 UND，不猜配置。24 組 PC-relative pairs 分別為 15 組 I-format／9 組 S-format，四個直接 JAL 邊均另證 rd／寬度／目標。保留 full-width 傳送長度、原 byte/halfword 截斷、callback 清除與 tail-call 次序，沒有額外加入 payload 界限或成功條件。留存 SDK 可條件性解釋 32B RF descriptor 欄位，但尚未綁定實體 resident ROM 版本。原 MCU／ROM ABI／IRQ／stack、RAM 配置與生命週期、完整功能、final link／短跳距離、V4.1.60 差異與 OTA 尚缺證。全程離線，只編譯與靜態 ELF 核對，沒有執行／模擬原或重建 target，沒有網路、身分資料或硬體操作。[R41 封存](analysis/round41/README.md) 保留。
