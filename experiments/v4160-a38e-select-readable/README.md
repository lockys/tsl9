# v4.1.60 `0xA38E..0xA4EE`：輪詢與輸出代碼選擇

`select.c`（僅離線結構化描述；RAM 位元組位於 `0x2000BED0` 區塊：`+1` done、`+2` ticks、`+3` code_in、`+4` latched，另有 `GP+357` kind）：

- `0xA38E` `sel_ready`：令 `v=(kind−1)&255`；`v>1` 時回傳「enabled? 0 : 1」；否則依 `0xABF2()` 結果回傳 `enabled? (enabled&1) : 1`（忙碌）或 `enabled&1`（不忙）。
- `0xA3CC` `sel_poll`：`0x10402() > 34` 時再取 `0x10556() < 61` 為條件；忙碌時需 `0xAB5E()==2` 且條件成立，不忙時只需條件；成立→`done=1`，`sel_ready` 真則尾呼叫 `0xAC0A(1)`；不成立→`ticks++`，超過 29 次則歸零、`done=1`、取消自身計時器（`0x90B0(0xA3CC)`），否則 `timer_start(0xA3CC, 0, 1000, 0)` 重新排程。
- `0xA476` `sel_code(x, y)`：`(x−1)&255 ≤ 1` 時才動作；`kind≤10` 且 `1630>>kind` 的 bit0 為 1（kind ∈ {1,2,3,4,6,9,10}）→ `0xCD58(code, 4)`，code 依 y 與 x==2 為 6／2（y≠0）或 4／8（y＝0）；否則 `0xB6F4(6 + c)`，c＝y ? (x≠2) : (x==2)。
- `0xA4CC`：`sel_code(code_in, 0)`；`0xA4D8`：`latched=1` 後 `sel_code(code_in, 1)`。

`test.py`（`rv.py` 增補 `srl`；`0x8202` 真實執行，其餘 9 個 callee 為邊界 stub）20,000 組隨機 kind／enabled／RAM 位元組／callee 回傳：事件序列（含忙碌查詢次數）與引數、回傳值、RAM 位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xA4EE` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-a38e-select-readable/test.py
```
