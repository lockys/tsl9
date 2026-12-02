# 原機執行層進度

最終目標保持為原硬體可接受、可由原 BLE OTA 安裝並啟動的 C/C++ Runtime BIN。目前只有功能模組的 RV32 ET_REL 物件，沒有 linked firmware；native-BIN 目標仍為 active。

| 必要條件 | 現在證據 | 狀態 |
| --- | --- | --- |
| 固定來源／位址 | 原 Runtime／BOOT hash、startup／向量／ROM handoff 靜態證據 | 固定版本已知，非裝置 dump |
| 功能原生來源 | dnd_actions.c 同源 C/C++ host pass、RV32 object inspection | 已新增十個入口的純執行模組 |
| 原五個核心入口 | R23/R24 仍經 host tf_model adapter | 尚待 freestanding port |
| callback backend | RAM、ROM56、16F4A、排程 API 明示 | host 有 adapter；原機綁定未完成 |
| 板／核心／ROM 身份 | 使用者裝置為 TSL9；完整 MCU／PCB、resident ROM 未確認 | 缺資料 |
| startup／linker／IRQ／BSP | 固定映像有直接靜態證據；尚無本板 target project | 未實作／驗證 |
| BLE／radio／Flash／CAN／watchdog | 各有部分契約與 host 模型 | 完整原生必要鏈未完成 |
| linked ELF／raw BIN／接受規則 | 尚無 target linked image；OTA 分頁格式僅局部證據 | 未達成 |
| 恢復與實體台架驗收 | 沒有硬體操作 | 未執行 |

R23 的詳細原機審查保留在 [hardware-build/README.md](C:/Users/locky/Documents/projects/re-tsl9/analysis/round23/hardware-build/README.md)；其133項通過是更新前 R19 source identity 的歷史審查，不是現在 live source 的驗收。現在程式身份使用專案 verify-integrity.ps1 核對。

沒有以零填未確認 metadata、猜 pinmap、替換原啟動鏈或規避任何 gate。通用 rv32imac／ilp32 編譯只證明功能物件的工具支援；不證明 WCH vendor 指令、實體 ISR、ROM、時鐘或 OTA 相容。

使用者尚未選擇完整 Runtime 重建或保留原下層的混合映像；本輪可重用的 C 模組適用於後續設計，不代表已替使用者選擇某一路線。
