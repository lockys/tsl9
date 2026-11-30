# v4.1.60 `0x14C7E`／`0x14C8A`：新連線路徑與槽表初始化

`newconn_tableinit.c`（僅離線結構化描述）。

- `new_connection`（`0x14C7E`）：命令派發器「id 找不到」的路徑。把 id 插入空槽（`slot_table_op(id, 2)`，`0x13E0E`）、排程 tick 處理器 `0x13DD4`（延遲 300）、回覆 `send_byte(id, 168, 255)`。這補齊了 `0x140BA` 預設路徑的「找不到」分支。
- `slot_table_init`（`0x14C8A`）：清空 `0x2000C794` 兩槽表——`fill` 10 位元組為 0，再把兩槽標為空（id=`0xFFFE`、active=0、flag=0）。

`test.py`：以 `rv.py` 從各入口執行原始指令（相關 provider 設為邊界），隨機化 id 與表格垃圾值，與獨立模型比對共 40,000 組：新連線的插入＋排程＋回覆，以及初始化後兩槽皆為 `0xFFFE` 皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14c7e-newconn-tableinit-readable/test.py
```
