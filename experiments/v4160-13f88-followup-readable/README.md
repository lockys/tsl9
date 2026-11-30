# v4.1.60 `0x13F88`：tick 處理器的後續回呼

`followup.c`（僅離線結構化描述）。`0x13DD4` tick 處理器所排程的後續回呼。對 `0x2000C794` 表格每個 `id!=0xFFFE`、旗標（`+5`）`==0`、active（`+4`）非 0 的槽，以 `send_byte`（`0x13F66`）在通道 175 送出單一位元組值 2；最後尾呼叫 `0x94EE` 並帶入 `(0x9508, 0, 1)`。

`test.py`：以 `rv.py` 從 `0x13F88` 執行原始指令（`0x13F66`／`0x94EE` 設為邊界），隨機化表格槽（偏置旗標 0／非 0）並與獨立模型比對 20,000 組：每個合格槽的 `send_byte(id, 175, 2)` 與結尾 `finish(0x9508,0,1)` 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13f88-followup-readable/test.py
```
