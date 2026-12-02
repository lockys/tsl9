# 0x145e6–0x14636 靜態記憶體操作清單

在 repository root 執行 `python -B experiments/v4160-opaque-145e6-memory-footprint-turn24/survey.py`，以及相同命令加 `-O`。兩者預期 exit 1、`passed: false`；`bounded_passed: true` 僅表示有限檢查完成。

逐條使用 turn23 的 pinned RV32IMAC 子集按位 decoder，掃描精確 80 bytes、30 條指令，在 0x14632 JAL 結束。非完整 ISA decoder：不支援編碼會停止而不推定沒有記憶體操作。手抄 turn23 listing 的獨立 expected table，逐項比較 decoded 結果；各記憶體指令原始 bytes 另從 BIN 對照。每列每欄實際變異及每列刪除均測試 validator 的指定錯誤，共 50 次；這些是表格 mutation，並非 target 執行。BIN、source 與 turn23 decoder 均於前後驗證 SHA-256；source hash 是既有 source 表述的 pin，不是自動證明 source/BIN 語義等價。

| PC | bytes | 操作 | 寬度 | 資料暫存器 | 編碼位址 |
|---|---|---|---|---|---|
| 145e6 | 2257 | signed load | 4 | x14 | sp+40 |
| 145e8 | 9256 | signed load | 4 | x13 | sp+36 |
| 14602 | 8646 | signed load | 4 | x13 | sp+64 |
| 1462c | bac0 | store | 4 | x14 | sp+64 |
| 1462e | 2302f104 | store | 1 | x15 | sp+68 |

sp 指窗口入口的符號值；未發現寫 sp 的指令。僅當 base 直接為未改寫的 sp 時計算表達式，其他標記 unresolved。32-bit signed load 在 RV32 中的位元寬度與暫存器相同；store 無 signedness。這些僅為線性靜態編碼，沒有假設讀取值、可達性、實際 mapping、存取有效性或呼叫後行為。無模擬、target 執行、硬體或編譯。
