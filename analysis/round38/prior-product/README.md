# re-tsl9

固定 TSL9 Runtime／BOOT 的 C11／C++17 重建。R37 補上時鐘／中斷初始化、延遲校正及 watchdog 初始化，另含四個完整 RCC helper：共 7 函式、120 條指令／344B。原生部分用可讀 RV32 inline assembly 保留原暫存器與 CSR／MMIO 次序。**尚無可原機啟動或藍牙燒錄的 BIN**；來源是 server V4.1.00，並非原機 V4.1.60 dump。

- [本輪程式](experiments/tsl9-contract-model/src/target_board_init.c)／[介面](experiments/tsl9-contract-model/src/target_board_init.h)：三個 C API 對應 9A20、19490、9E66；asm 名稱沿用 R36 caller boundary，名稱含 unported 的三個歷史符號現在已由實際函式定義。
- 9A20 保留六次 enable／reset helper 呼叫、CSR800 clear／set 0x88 與六筆中斷控制寫入；四個 helper 均保留 early RET 之後另一分支。19490 先寫 GP+382 byte，再寫 GP+380 halfword；9E66 保留五筆 32-bit watchdog 寫入。
- [本輪報告](analysis/round37/README.md)、[原機條件](analysis/round37/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地實測](verification-local.json)、[產品清單](export-manifest.json)。

C／C++ unit 各 2,476B，3 公開定義／0 UND／6 relocation；八物件 platform 為 23,548／23,668B，17 公開定義／27 UND／171 relocation，無 writable allocated section。27 UND 是 8 個配置／資料及 19 個實際功能 callee，不能換算成完成率。原 86 函式與向量另核對保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-board-init-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-board-init-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

原碼暫存器位址只支持候選周邊解讀；實體 MCU、時鐘、watchdog timeout、ROM、IRQ ABI、RAM／資料初始化、所有功能、最終 link 及 OTA 均未完成。全程離線，不執行／模擬原 firmware 或 IRQ，不做 BLE／CAN／UART／Flash。[R36 封存](analysis/round36/README.md)保留。
