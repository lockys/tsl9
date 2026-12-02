# re-tsl9

TSL9 固定 Runtime／BOOT 的 C11／C++17 freestanding 重建。R49 補上原 1524E 功能初始化及 26 個直接 helper，共 27 函式（241 指令／746B），整合為 20 物件 RV32 執行層。C／C++ 函式內以明確 RV32 組語保留原指令與寄存器契約。**目前沒有可在原硬體啟動或透過藍牙燒錄的 BIN**。來源仍 server V4.1.00，尚非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_feature_init.c)／[介面](experiments/tsl9-contract-model/src/target_feature_init.h)。原 C634 完整 18B 透過 strong hidden alias 共用。
- [R49 報告](analysis/round49/README.md)、[原機必要條件](analysis/round49/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原 925A→1524E 已連到真實定義；舊 200 個實體函式、214 FUNC 名稱與 14 個 hidden alias、353B allocated readonly data、82/62 向量證據保存。

兩語 unit 均 8852B ET_REL，1 public／17 UND／59 reloc。20 物件 platform C／C++ 為 74928／75048B，40 public＋15 hidden／55 UND／610 reloc，227 實體函式／242 FUNC 名稱。十九個舊 raw 中十八個 SHA 相同；TX 僅因 alias 更改容器，舊 body／metadata／重定位另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-feature-init-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-feature-init-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

55 UND＝42 layout/data＋4 direct callee＋9 callback 位址引用。新增 14 RAM 基址與 AEEC callback 保持明確 UND；BFB0 由既有 BFB4−4 表示，並非新增配置或已證 alias 結構。AF18 保存低 byte 寫入與完整 a0 往下傳的差別；C516 保留兩次 fresh ROM provider 讀取。清除參數不代表實體成功或時間單位，不能推算整個 BIN 完成率。

沒有原或重建 target 執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／short jumps、V4.1.60 差異與 OTA 仍未證。[R48 封存](analysis/round48/README.md)保持完整。
