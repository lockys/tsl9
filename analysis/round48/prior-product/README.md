# re-tsl9

TSL9固定Runtime／BOOT的C11／C++17 freestanding重建。R47補上原1290A CAN路由設定與完整濾波器相依鏈，共5函式（254指令／730B），整合至18物件RV32執行層。C／C++函式內以明確RV32組語保存原指令與寄存器契約；不是復原出的原始專案。**目前沒有可在原硬體啟動或透過藍牙燒錄的BIN**。來源仍server V4.1.00，尚非原機V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_can_filters.c)／[介面](experiments/tsl9-contract-model/src/target_can_filters.h)。既有SPI write／wait／write-reg三body以strong hidden alias共用，無重複code。
- [R47報告](analysis/round47/README.md)、[原機必要條件](analysis/round47/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原12B3C／12B56→1290A已連到真實定義；舊182個實體函式、10個hidden alias、向量與全部353B allocated readonly data保存。

兩語unit均2824B ET_REL，1public／3UND／9reloc。18物件platform C／C++為60524／60644B，38public＋13hidden／35UND／481reloc，187實體函式／200FUNC名稱。十七個舊raw中十六SHA相同；TX只因3alias改容器hash，全部舊body／metadata／重定位另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-can-filters-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-can-filters-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

35UND＝21layout/data＋6directcallee＋8候選callback位址，不是剩餘功能數。保留raw32 channel與byte-wrapped gate的差別、ROM tail的live a2、copy cap／partial stack與fresh MMIO；沒有替換為bool成功碼或額外channel防護。沒有原或重建target執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／short jumps、V4.1.60差異與OTA仍未證。[R46封存](analysis/round46/README.md)保持完整。
