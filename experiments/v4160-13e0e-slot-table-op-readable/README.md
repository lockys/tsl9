# v4.1.60 `0x13E0E`：槽表管理（移除／啟用／插入）

`slot_table_op.c`（僅離線結構化描述）。管理 `0x2000C794` 兩槽表（每槽：`+2` id、`+4` active、`+5` flag），依 `op` 分流：

- `op 0`（移除）：找 id 相符的槽，設 id=`0xFFFE`、active=0、flag=0。
- `op 1`（啟用）：找 id 相符的槽，設 active=1、flag=0。
- `op 2`（插入）：把 id 放入第一個空槽（id==`0xFFFE`），設 active=0、flag=0。

槽 0 優先於槽 1；無相符／無空位則不變動。這是前面諸多遙測函式所讀的那張槽表的註冊／註銷／啟用入口。

`test.py`：以 `rv.py` 從 `0x13E0E` 執行原始指令，隨機化表格（偏置空槽與相符 id）與 `op`，與獨立模型比對 20,000 組：三種操作後的 12 位元組表格內容皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13e0e-slot-table-op-readable/test.py
```
