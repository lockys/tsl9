# R23：免打擾核心 C/C++ 實作與原機 BIN 目標

2026-10-18。已把固定 BIN 的免打擾核心實作成 C，沿用既有 C11／C++17 共用來源、RAM 與 provider 架構。原機藍牙 OTA BIN 是持續中的最終目標；**本輪交付仍是可編譯的 host 模型，沒有產出可刷寫的替代韌體。**

目前程式：[general_helpers.c](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/general_helpers.c)、[ram_bridge.c](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/ram_bridge.c)、[測試](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/tests/test_dnd_core.c)。專案功能盤點見 [FEATURE-COVERAGE.md](C:/Users/locky/Documents/projects/re-tsl9/FEATURE-COVERAGE.md)。

## 這輪新增的程式

| 固定 Runtime 入口 | C/C++ 實作範圍 |
| --- | --- |
| 0x16F4A | 設定 nibble、jitter、間隔計算與兩個事件排程 |
| 0x17024 | 對當前 task 發送事件 1 |
| 0x17048 | 原始 32-bit 啟停參數、byte 儲存、admission、取消順序與回饋 |
| 0x170E2 | 任務事件優先序、重排程、觀察 gate 與明示 A212 邊界 |
| 0x17176 | 清零、任務註冊、低 8-bit task ID 與初始化前綴 |

透明 helper 843A／8214／8294／9EDC／AB12／1049A／9770 接入同一 RAM。BLE A1 經 typed a0／a1 分派；註冊的 170E2 能從重建 kernel 的 SystemProcess 到達核心，回饋重用既有 pulse builder。ROM provider 的 HALT／TRANSFER 不會被成功 fallback 覆蓋。

保留原始 0x100 與 0 的分支差異，0xFFFFFFFF 註冊返回值不當成負值 sentinel，ROM 呼叫後重新讀取會變動的 task／config。缺少資訊時保留已知副作用前綴再停止。**A212 是原 BIN 內尚未移植的下游本體，仍需 provider；不能把這輪稱為完整免打擾功能。**

## 實測與獨立審查

| suite | C11 | C++17 |
| --- | --- | --- |
| DND core | 19 組／607 項／0 失敗 | 19 組／607 項／0 失敗 |
| system bridge | 8／473／0 | 8／473／0 |
| coupled | 8／2244／0 | 8／2244／0 |
| gate integration | 8／181／0 | 8／181／0 |
| general helpers | 18／186／0 | 18／186／0 |
| general BLE | 18／1545／0 | 18／1545／0 |
| 本輪主代理執行合計 | 79／5236／0 | 79／5236／0 |

使用 MSVC 14.44.35207、C11／C++17、DND 的 /W4 /WX /Od。來源與執行檔身份、輸出摘要保留在 [test-results.json](test-results.json)。早期 R19 baseline 控制實際失敗：各 14 組／571 項／552 失敗；後續新增橋接測試先出現 17 組／598 項／5 失敗，修正 kernel route 與 ROM80 fallback 後通過。不同時點的測試數量不同，不作同一套測試的等值對照。

獨立 reviewer 再執行 DND 兩種語言各 607 項通過，已關閉兩個橋接發現，見 [最終審查](dnd-contract-review/final-resolution.md)。舊 review 與 RED 收據保留，不改寫成原本就通過。

所有行為測試執行的是新寫的 host 程式與合成 provider，不執行／模擬原 BIN，也不存取第三方服務或 BLE／CAN 硬體。這些數字不是原韌體覆蓋率或實體動作證據。目的目錄重跑結果見 [專案本機收據](C:/Users/locky/Documents/projects/re-tsl9/verification-local.json)。

## 原機 BIN 尚缺的條件

[原機建置審查](hardware-build/README.md) 已按原 bytes／來源完成 133 項靜態核對。現有 host 模型的 RAM 與 known 陣列本身佔 128 KiB；它不是原機原生執行層。通用 RV32 object 也未完成 target 連結。

仍缺確切 MCU／PCB、實體 ROM／SDK ABI、完整 startup／linker／IRQ／radio／Flash 執行層、rootloader 與更新接受／恢復條件。已確認的 OTA 分頁與 readback 只證明局部傳輸格式，不證明替代映像可啟動。

[原機目標契約](native-target-contract.md) 記錄兩個待答設計條件：使用者硬體身份，以及是否接受保留原廠下層的混合映像。沒有答案前不假定型號、pinmap 或此設計授權。下一個軟體切片是 A212 下游 C 移植與離線映像結構驗證。

## 證據與交付

固定 Runtime SHA-256：`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；BOOT：`650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`。

本輪語義依據為原工作區 R20 native-core、R21 scheduler 與 R22 靜態閉合；本輪未修改這些封存。來源基線見 [source-baseline.json](source-baseline.json)，R23 的變更見專案 [export-manifest.json](C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json)。目前專案來源更新會取代 R22 當時對 live R19 的一致性快照，舊 R22 封存與收據維持歷史含義。
