# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 離線行為模型。R23 已把免打擾核心接進既有共用 RAM、BLE A1 與任務橋接；保留 R19 的其他功能。

**目前可以在電腦編譯與測試，尚未產出可在原硬體啟動或經藍牙燒錄的替代 BIN。** 原始 BIN 只作唯讀資料，不在主機執行或模擬。最終目標仍是原機 OTA 相容的 C/C++ 韌體；進度與缺少條件見 [R23 報告](analysis/round23/README.md) 及 [原機建置審查](analysis/round23/hardware-build/README.md)。

## 程式與證據

- [src](experiments/tsl9-contract-model/src)：原有 OTA、BLE、CAN、ROM 候選模型與本輪 DND 核心。
- [DND 實作](experiments/tsl9-contract-model/src/general_helpers.c)、[共用橋接](experiments/tsl9-contract-model/src/ram_bridge.c)、[DND 測試](experiments/tsl9-contract-model/tests/test_dnd_core.c)。
- [功能盤點](FEATURE-COVERAGE.md)：區分已移植範圍與未閉合功能。
- [本機交付驗證](verification-local.json)、[交付檔案清單](export-manifest.json)：目前來源身份與目的目錄實測結果。
- [R19 歷史 manifest](evidence/round19-export-manifest.json)、[R19 歷史測試](evidence/round19-local-verification.json)：更新前的快照。R20–22 的分析封存與收據保持不變。

保留既有 `experiments/tsl9-contract-model` 目錄，讓建置相對路徑有效。兩份固定 BIN 位於 `apk-analysis/tsl9-server-current`，只供測試讀取。沒有複製 APK、個人 UID／VIN、API 回應或憑證。

## 執行

本機條件：Windows、PowerShell 7、Visual Studio 2022 Build Tools，MSVC 14.44.35207 x64。腳本使用本機既有工具路徑；換機需核對路徑。

```powershell
pwsh -NoProfile -File .\verify-integrity.ps1
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-core
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-core -Cpp
```

其他既有 suite 保留。測試只編譯新寫的 host 程式，使用合成 RAM／provider 與固定資料，產物位於模型的 `build`；不會連線或連接硬體。

R23 的 DND 測試在 C11、C++17 各通過 19 組／607 項檢查，獨立 reviewer 亦各重跑通過。連同此次執行的五項相關 regression suite，每種語言共 79 組／5,236 項、0 失敗；這是指定 host 測試總和，不是原始 BIN 覆蓋率。R19 全套歷史數字保留於原收據，不當成本輪重新測過。

## 尚缺範圍

DND 的 `0xA212` 原生下游本體仍是明示 provider 邊界；缺少 provider 便停止，不能當成完整免打擾功能。其他 mode/helper、完整 BLE／radio／Flash、板級啟動、中斷、ROM ABI 與實體 MCU／PCB 身份仍有缺口。

現有 `tf_model` 的 RAM 值與 known 陣列本身已佔 128 KiB，屬於 host 分析用途。原機需要另外的目標執行層、linker／startup／IRQ／ROM 綁定與映像驗收，不能直接把本模型交叉編譯後改副檔名當作韌體。尚未做任何 BLE／CAN 硬體測試或刷寫。
