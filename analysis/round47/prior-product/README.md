# re-tsl9

TSL9固定Runtime／BOOT的C11／C++17 freestanding重建。R46補上Timer排程／初始化與RF初始化三個原callee及完整相依鏈，共12函式（325指令／932B），整合至17物件RV32執行層。C／C++函式內使用明確RV32組語保存原指令與ABI；不是復原出的原始專案。**目前沒有可在原硬體啟動或以藍牙燒錄的BIN**。固定來源仍為server V4.1.00，尚非原機V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_rf_timer.c)／[介面](experiments/tsl9-contract-model/src/target_rf_timer.h)；Timer stop34B、gate42B、scheduler cancel116B各以一個strong hidden alias共用舊本體。
- [R46報告](analysis/round46/README.md)、[原機必要條件](analysis/round46/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原924C→9936（2B C.JAL）、9262→17176、12B26→9432已連到真實定義；舊170個實體函式及七alias、向量與全部353B allocated readonly data保存。

兩語unit均5584B ET_REL，3public／9UND／45reloc。17物件platform C／C++為58520／58640B，37public＋10hidden／36UND／472reloc，182實體函式／192FUNC名稱。十六個舊raw中十三SHA相同；peripherals／can_transmit／rf_queue只因新增alias改容器hash，舊body與重定位另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-timer-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-timer-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

36UND＝21layout/data＋7directcallee＋8候選callback位址，不是剩餘功能數。Timer state沿用原2000BEBC，state2000BFB4及callback13B5C／170E2維持明確UND。保留raw32 gate、截位store、fresh reads、整數計算與不固定的返回路徑，不猜RAM配置或物理時間／成功狀態。沒有原或重建target執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／short jumps、V4.1.60差異及OTA仍未證。[R45封存](analysis/round45/README.md)保持完整。
