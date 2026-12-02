# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 程式。R25 已將免打擾五個核心入口、模式 producer、查詢與取消路徑整合到同一份 freestanding C 來源；既有 BLE／kernel／共用 RAM 橋接使用同一演算法。

**目前有主機測試與 RV32 物件，尚無可在原硬體啟動或經藍牙燒錄的完整替代 BIN。** 來源為固定 server V4.1.00，不能當成使用者 V4.1.60 裝置的 dump。[本輪報告](analysis/round25/README.md) 與 [原機條件](analysis/round25/native-target-status.md) 記錄證據和缺口。

## 程式

- [dnd_actions.c](experiments/tsl9-contract-model/src/dnd_actions.c)／[介面](experiments/tsl9-contract-model/src/dnd_actions.h)：core＋actions 共用來源，只有stdint，沒有主機 RAM 陣列、heap 或 MMIO。
- [general_helpers.c](experiments/tsl9-contract-model/src/general_helpers.c)：主機 RAM／ROM／回饋／報告的 adapter，已移除重複的核心和取消演算法。
- [獨立 module 測試](experiments/tsl9-contract-model/tests/test_dnd_freestanding.c)：不編譯 tf_model、ram_bridge 等主機模型即可測試核心。
- [功能盤點](FEATURE-COVERAGE.md)、[交付清單](export-manifest.json)、[目的目錄驗證](verification-local.json)。

原五個核心入口為16F4A／17024／17048／170E2／17176；新的 da_run_pair 明確傳遞 a0／a1，da_run 保留 a1=0 相容方式。B57E→16F4A、170E2→A212、1049A→908E 均在共用程式內執行。9432 回饋建構及13B5C 報告仍是明示的下游依賴；ROM／RAM／排程也需要目標 backend。

## 驗證

Windows、PowerShell7、MSVC14.44.35207 x64；RV32 使用既有 NDK27.1.12297006 LLVM。換機需核對腳本內工具路徑。

```powershell
pwsh -NoProfile -File .\verify-integrity.ps1
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-freestanding
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-freestanding -Cpp
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-native
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-native -Cpp
```

本輪主代理在 staging 執行15項 host suite，每種語言142組／23,121項、0失敗；其中新獨立模組9組／472項，core19／612，actions14／10,958。歷史全套沒有全部重跑。目的目錄的重跑範圍以 verification-local.json 為準。

RV32 C／C++物件為7,040／7,476 bytes，ET_REL、entry0；沒有未解析符號或可寫 allocated section，唯一重定位指向已定義的 da_run_pair。這是需要連結與 callback backend 的功能物件，不是韌體映像。

## 原機缺口

精確 MCU／PCB／resident ROM、target startup／linker／IRQ、BLE／radio／Flash／CAN／watchdog runtime、必要 consumer／設定事件鏈與更新接受／恢復規則尚未完成。使用者尚未選擇完整 Runtime 或保留原下層的混合映像。原機 backend 與實體驗證不能由主機測試替代。

固定 BIN 僅作唯讀資料；測試執行自寫 host 程式。沒有原 BIN 執行／模擬、第三方API、BLE／CAN／UART／Flash硬體操作或刷寫。歷史 manifest／測試保留於evidence，R20–24封存不變；更新前受影響來源另有本輪備份。
