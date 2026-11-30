# v4.1.60 `0x1439E`：opcode 169 處理器（4 位元組紀錄比對與移除）

`cmd_169.c`（僅離線結構化描述）。第二層 opcode 169 的處理器：

- `val <= 25` → 回覆 `send_byte(id, 169, 2)`。
- `val > 25` 且 `frame[18..21] != record[12..15]`（作用中紀錄 `*(gp+84)`）→ 回覆 `send_byte(id, 169, 0)`。
- `val > 25` 且 4 位元組相符 → 把 `frame[22..25]` 複製到 `record[12..15]`、以 `0x13138` 傳送、移除槽（`slot_table_op(id, 0)`，`0x13E0E`）、回覆 `send_byte(id, 169, 1)`、並排程 `0x8E18`（延遲 100）。

`test.py`：以 `rv.py` 從 `0x1439E` 執行原始指令（複製／`0x13138`／`0x13E0E`／`0x13F66`／`0x9124` 設為邊界，預置 epilogue 返回位址），隨機化 id／訊框／值／紀錄並偏置使比對相符，與獨立模型比對 20,000 組：值閘、比對分支、相符路徑的完整事件序列與紀錄更新皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1439e-cmd-169-readable/test.py
```
