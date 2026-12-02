# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 程式。R30 加入完整 GATT 接收回呼 0x8B2E 的狀態機及實際 C 函式指標的 portable GATT 註冊描述器，與既有 BLE role／runtime 共用 RAM 及時鐘。**尚未產生可原機啟動或藍牙燒錄的 BIN**。固定來源為 server V4.1.00，並非使用者原機 V4.1.60 dump。

- [gatt_parser.c](experiments/tsl9-contract-model/src/gatt_parser.c)／[介面](experiments/tsl9-contract-model/src/gatt_parser.h)：入口判斷、CCCD 尾呼叫、逾時、分段與連續封包、長度及校驗狀態機；時鐘直接呼叫既有 DA 0x81B0 C 本體。
- [gatt_runtime.c](experiments/tsl9-contract-model/src/gatt_runtime.c)／[介面](experiments/tsl9-contract-model/src/gatt_runtime.h)：實際 readonly C callback、同一 RAM provider、共用 DA_ROM124 時鐘；保留 BR callback 與 GATT 間的 TRANSFER 邊界。
- [本輪報告](analysis/round30/README.md)、[回呼界線](analysis/round30/callback-binding.md)、[原機條件](analysis/round30/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

0x13E6A 命令分派仍是必要 provider，沒有略過其驗證或自行模擬授權。ROM304 只重建 0x8FA4 呼叫元件，參數 4／16 的意義與屬性表範圍尚未證實；不宣稱完整初始化。portable table 明定 context，**不是可直接傳給原 ROM 的表**；prototype、無 context thunk、IRQ 及原機 ABI 仍待證明。

R30 staging 重跑 7 個 host suite，C／C++ 各 32 組、2,031 checks、0 失敗。獨立 fixtures 另有收據，不能加總成原 BIN 覆蓋率。RV32 DA+GP 部分連結 C／C++ 為 14,380／15,476 bytes、6 exports、5 defined relocations；九物件 bundle 為 34,000／36,856 bytes、38 exports、102 defined relocations，均 0 undefined／writable allocated section。這些是 ET_REL，沒有最終韌體、啟動入口或 OTA 證據。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite gatt-parser
pwsh -NoProfile -File ./verify.ps1 -Suite gatt-runtime -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite gatt-runtime-native
pwsh -NoProfile -File ./verify.ps1 -Suite gatt-runtime-native -Cpp
```

工具環境為 Windows／PowerShell7／MSVC14.44.35207 與 NDK27.1.12297006 LLVM，換機須核對路徑。只讀原 BIN、執行自製測試；無網路、原 BIN 執行／模擬或 BLE／CAN／Flash／實機刷寫。[R29 封存](analysis/round29/README.md)保留。
