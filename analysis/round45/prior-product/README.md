# re-tsl9

TSL9 固定 Runtime／BOOT 的 C11／C++17 freestanding 重建。R44 補上 CAN 發送入口、狀態接收、SPI 傳輸及相依 helper，共17個完整原生函式（616指令／1728B），整合至十五物件RV32執行層。為維持原指令與ABI，C／C++函式內使用明確RV32組語；不是復原出的原始專案。**目前沒有可在原硬體啟動或以藍牙燒錄的BIN**。來源仍為server V4.1.00，尚非原機V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_can_transmit.c)／[介面](experiments/tsl9-contract-model/src/target_can_transmit.h)；[既有周邊程式](experiments/tsl9-contract-model/src/target_peripherals.c)以兩個strong hidden alias共用原26B clock及92B enqueue，沒有重複碼。
- [R44報告](analysis/round44/README.md)、[原機必要條件](analysis/round44/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 8202、C612、12864、1687E四個原外部callee已有真正本體；16750獨立入口與8518線性反組譯邊界另經fresh靜態解析確認。

兩語unit均6496B ET_REL，4public／3UND／37reloc。十五物件platform C／C++為51104／51224B，32public＋5hidden／36UND／404reloc。共163個實體函式／168個FUNC名稱；舊146個實體函式與三個alias、向量及全部353B allocated readonly data保存。十四個舊rawobject只有peripherals因新增alias改變hash，其原六個本體與重定位另證保存，其餘十三個raw SHA相同。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-can-transmit-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-can-transmit-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

36UND=19layout/data＋12directcallee＋5候選callback位址，不是剩餘功能數。CAN狀態record原2000C28C維持獨立UND，不猜RAM配置或與既有32×12B slots的alias。保留原raw DLC、fresh length reread、word讀取、MMIO與ROM呼叫次序；不推定傳輸成功或安全的硬體效果。未執行／模擬原或重建target，也未使用網路或硬體。ROM／MCU／RAM／IRQ／stack、完整功能、final link／短跳距離、V4.1.60差異與OTA仍未證。[R43封存](analysis/round43/README.md)保持完整。
