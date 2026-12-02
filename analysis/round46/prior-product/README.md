# re-tsl9

TSL9固定Runtime／BOOT的C11／C++17 freestanding重建。R45補上CAN與SPI周邊初始化兩個入口及五個直接helper，共7個完整函式（387指令／1084B），整合至16物件RV32執行層。C／C++函式內以明確RV32組語保存原指令與ABI；不是復原出的原始專案。**目前沒有可在原硬體啟動或以藍牙燒錄的BIN**。固定來源仍是server V4.1.00，尚非原機V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_bus_init.c)／[介面](experiments/tsl9-contract-model/src/target_bus_init.h)；[GPIO共用本體](experiments/tsl9-contract-model/src/target_scheduler_gpio.c)與[memset共用本體](experiments/tsl9-contract-model/src/target_can_transmit.c)各新增一個strong hidden alias，沒有複製code。
- [R45報告](analysis/round45/README.md)、[原機必要條件](analysis/round45/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 原9252→12B9C、925E→16DAC兩個初始化呼叫已接到真實本體；原163個實體函式及五個alias、向量與全部353B allocated readonly data保存。

兩語unit均3780B ET_REL，2public／5UND／23reloc。16物件platform C／C++為53980／54100B，34public＋7hidden／36UND／427reloc，170實體函式／177FUNC名稱。十五個舊rawobject中十三SHA相同；只有sgpio／can_transmit因新增alias改變容器hash，其舊本體與重定位另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-bus-init-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-bus-init-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

36UND＝20layout/data＋10directcallee＋6候選callback位址；不是剩餘功能數。新增aux block原2000C1B4與callback16C6C保持UND，不猜RAM配置、callback內容或實體初始化成功。保留CAN poll後fresh reread、錯誤回值傳遞、SPI分頻整數回繞及MMIO順序。沒有原或重建target執行／模擬、網路或硬體動作。MCU／ROM／RAM／IRQ／stack、完整功能、final link／短跳距離、V4.1.60差異與OTA仍未證。[R44封存](analysis/round44/README.md)保持完整。
