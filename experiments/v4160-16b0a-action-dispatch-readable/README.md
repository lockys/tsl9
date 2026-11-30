# v4.1.60 `0x16B0A`：動作派發

`action_dispatch.c`（僅離線結構化描述）。查詢 `0x16994(which, 44)`，依結果低兩位元經 `0x16A7C` 送出子動作，再尾呼叫 `0x16A30(which, 44, 0)`：`r&1` → `0x16A7C(which, 97)`；`r&2` → `0x16A7C(which, 113)`。為 `0x17002` 所呼叫，填補高位址區未還原函式之一。

`test.py`：以 `rv.py` 從 `0x16B0A` 執行原始指令（`0x16994`／`0x16A7C`／`0x16A30` 設為邊界），隨機化 `which` 與查詢回傳，與獨立模型比對 20,000 組：查詢、兩位元的子動作與結尾尾呼叫皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16b0a-action-dispatch-readable/test.py
```
