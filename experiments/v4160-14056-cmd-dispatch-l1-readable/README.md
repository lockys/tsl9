# v4.1.60 `0x14056`：主命令派發器（第一層 opcode 解碼）

`cmd_dispatch_l1.c`（僅離線結構化描述）。韌體主命令派發器的進入點分類。此函式規模極大（巢狀 opcode switch，延伸至 `0x14C7E` 之後，是整個封包命令處理核心）。本批次只還原並驗證**第一層解碼**：依 `opcode`（`a1`）分流：

- `opcode ∈ {'E'(69),'R'(82),'S'(83),'U'(85),'W'(87)}` → 轉送 `0x9C4A(id, opcode, ptr, val)`。
- `opcode == 168` → 處理器 `0x14122`。
- `opcode == 173` → 處理器 `0x1417A`。
- `opcode == 174` → 處理器 `0x140EC`。
- 其他 → 預設紀錄查找路徑 `0x140BA`。

168／173／174／預設處理器（以及它們所抵達的第二層 opcode switch）於後續批次還原。

`test.py`：以 `rv.py` 從 `0x14056` 執行原始指令，將五個下一階段入口設為邊界，**窮舉** 全部 256 個 opcode 各 80 回合（共 20,480 組，隨機化 id／ptr／val），與獨立模型比對：每個 opcode 抵達的下一階段皆相符，且轉送路徑的 `0x9C4A(id, opcode, ptr, val)` 參數相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；僅驗證第一層派發決策。僅離線靜態分析。

```sh
python -I experiments/v4160-14056-cmd-dispatch-l1-readable/test.py
```
