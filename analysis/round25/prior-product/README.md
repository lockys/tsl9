# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 離線行為模型。R24 已把免打擾 A212／A128 下游實作為共用 C 模組，接回既有核心、共用 RAM 與任務橋接，並以同一來源完成 RV32 物件編譯；保留既有功能。

**目前可以在電腦編譯與測試，尚未產出可在原硬體啟動或經藍牙燒錄的替代 BIN。** 原始 BIN 只作唯讀資料，不在主機執行或模擬。最終目標仍是原機 OTA 相容的 C/C++ 韌體；進度與缺少條件見 [R24 報告](analysis/round24/README.md) 及 [原機建置審查](analysis/round24/native-target-status.md)。

## 程式與證據

- [src](experiments/tsl9-contract-model/src)：原有 OTA、BLE、CAN、ROM 候選模型與本輪 DND 核心。
- [freestanding DND 下游](experiments/tsl9-contract-model/src/dnd_actions.c)：十個入口，無主機 RAM 陣列；[介面](experiments/tsl9-contract-model/src/dnd_actions.h) 明示 RAM／ROM／排程依賴。
- [DND 實作](experiments/tsl9-contract-model/src/general_helpers.c)、[共用橋接](experiments/tsl9-contract-model/src/ram_bridge.c)、[DND 測試](experiments/tsl9-contract-model/tests/test_dnd_core.c)。
- [功能盤點](FEATURE-COVERAGE.md)：區分已移植範圍與未閉合功能。
- [本機交付驗證](verification-local.json)、[交付檔案清單](export-manifest.json)：目前來源身份與目的目錄實測結果。
- [R19 歷史 manifest](evidence/round19-export-manifest.json)、[R19 歷史測試](evidence/round19-local-verification.json)：更新前的快照。[R23 歷史 manifest](evidence/round23-export-manifest.json) 與 [R23 歷史測試](evidence/round23-local-verification.json) 亦保留；R20–23 分析封存保持不變。

保留既有 `experiments/tsl9-contract-model` 目錄，讓建置相對路徑有效。兩份固定 BIN 位於 `apk-analysis/tsl9-server-current`，只供測試讀取。沒有複製 APK、個人 UID／VIN、API 回應或憑證。

## 執行

本機條件：Windows、PowerShell 7、Visual Studio 2022 Build Tools，MSVC 14.44.35207 x64。腳本使用本機既有工具路徑；換機需核對路徑。

```powershell
pwsh -NoProfile -File .\verify-integrity.ps1
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-actions
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-core -Cpp
```

其他既有 suite 保留。測試只編譯新寫的 host 程式，使用合成 RAM／provider 與固定資料，產物位於模型的 `build`；不會連線或連接硬體。

R24 的 actions 測試在 C11、C++17 各通過 13 組／10,946 項，core 各 19 組／612 項。加上 12 項相關 regression suite，每種語言共 132 組／22,637 項、0 失敗。另以既有 NDK 編譯 RV32 C／C++ 物件，沒有未解析符號或可寫配置區段；物件需要 callback backend，尚非 linked image。這些數字只證明指定主機測試與編譯結果，歷史全套測試不當成本輪重跑。

## 尚缺範圍

DND 的 `0xA212`／`0xA128` producer 現在已由程式執行，CEBA 僅移植此處需要的四次 byte store。相關 CAN consumer、設定事件與其他必要 runtime 仍有未移植範圍，不能當成完整免打擾功能。其他 mode/helper、完整 BLE／radio／Flash、板級啟動、中斷、ROM ABI 與實體 MCU／PCB 身份仍有缺口。

既有 `tf_model` 的 RAM 值與 known 陣列本身已佔 128 KiB，屬於 host 分析用途；新 actions 模組已與這個容器分離，但 backend 仍需實作。原機需要另外的目標執行層、linker／startup／IRQ／ROM 綁定與映像驗收，不能直接把本模型交叉編譯後改副檔名當作韌體。尚未做任何 BLE／CAN 硬體測試或刷寫。
