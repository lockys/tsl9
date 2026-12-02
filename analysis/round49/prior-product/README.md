# re-tsl9

TSL9固定Runtime／BOOT的C11／C++17 freestanding重建。R48補上原12FDC啟動設定載入及12個default／writer函式，共13函式（395指令／1222B），整合至19物件RV32執行層。C／C++函式內以明確RV32組語保留原指令與寄存器契約；不是復原出的原始專案。**目前沒有可在原硬體啟動或透過藍牙燒錄的BIN**。來源仍server V4.1.00，尚非原機V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_settings_load.c)／[介面](experiments/tsl9-contract-model/src/target_settings_load.h)。既有9B6C page helper完整64B以strong hidden alias共用，不複製code。
- [R48報告](analysis/round48/README.md)、[原機必要條件](analysis/round48/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原9242→12FDC已連到真實定義；舊187個實體函式、13個hidden alias、向量及全部353B allocated readonly data保存。

兩語unit均7236B ET_REL，1public／8UND／70reloc。19物件platform C／C++為66936／67056B，39public＋14hidden／41UND／551reloc，200實體函式／214FUNC名稱。十八個舊raw中十七SHA相同；config_storage只因alias改容器hash，全部舊body／metadata／重定位另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-settings-load-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-settings-load-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

41UND＝28layout/data＋5directcallee＋8候選callback位址。新增六RAM及一opaque常數引用皆未配置或取出內容；符號增加不代表剩餘功能數。保留copy operand112／133與page256讀取間未由本體初始化的尾段、post-clear fresh mask讀、GP84實際pointer、最後tail與raw返回；不補零或統一成功碼。沒有原或重建target執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／short jumps、V4.1.60差異與OTA仍未證。[R47封存](analysis/round47/README.md)保持完整。
