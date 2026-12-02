# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 freestanding 重建。R41 補上藍牙服務初始化 12388 與 RTC 啟動完整相依鏈，共 15 個函式、627 指令、1930B；以可讀 RV32 inline assembly 保留原暫存器、ROM、GP、stack 與 MMIO 次序。**目前沒有可在原硬體啟動或以藍牙燒錄的 BIN**。分析來源為 server V4.1.00，尚非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_ble_services.c)／[介面](experiments/tsl9-contract-model/src/target_ble_services.h)：12388 保留 17 次 fresh ROM 呼叫；RTC 校正包含完整 18FEE..19418 及 RET 後尾段。
- [既有 board](experiments/tsl9-contract-model/src/target_board_init.c) 與 [事件程式](experiments/tsl9-contract-model/src/target_events.c) 各新增一個 hidden internal alias，讓 RTC 共用原本的 18E96／18FC6 實際本體。
- [R41 報告](analysis/round41/README.md)、[原機條件](analysis/round41/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[產品清單](export-manifest.json)。

C／C++ 單元皆為 6612B ET_REL，2 個公開定義、8 UND、39 relocation；十二物件 platform 為 36604／36724B，24 公開定義、2 hidden alias、37 UND、257 relocation。原 114 函式與向量保留；兩個舊物件因新增 alias 改變容器 hash，其函式本體維持一致，其餘九個舊物件 hash 保留。沒有新配置 RAM／RO data，原 13B 廣播資料保留。37 UND 是 15 layout/data、17 directcallee、5 候選 callback 位址，不能換算成剩餘功能數。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-services-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-services-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

112BE／11844／196B0 回呼維持 opaque，只重建其位址引用；三個新 RAM pointer 未配置。18FEE 的 signed DIV、fresh MMIO、有限外圈與無界 inner waits 均保留，但未驗證物理校正結果。原 MCU／ROM ABI／IRQ／stack、資料初始化與生命週期、完整功能、final link／壓縮跳轉距離、V4.1.60 差異與 OTA 尚缺證。全程離線，只編譯與靜態 ELF 核對，沒有執行／模擬原或重建 target，沒有網路、身分資料或硬體操作。[R40 封存](analysis/round40/README.md) 保留。
