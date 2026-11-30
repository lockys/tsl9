# v4.1.60 `0x10D9A`：尋找第一個空槽

`find_free_slot.c`（僅離線結構化描述）。在三個槽記錄（id 半字位於 RAM `0x2000BFEE`、`0x2000BFFA`、`0x2000C006`，stride 12；id==`0xFFFE` 表示空）中，回傳第一個空槽的索引（0／1／2），皆非空則回傳 3。填補 `0x10D9A..0x10DCA` 空隙。

`test.py`：以 `rv.py` 從 `0x10D9A` 執行原始指令，隨機化三槽 id 並偏置 `0xFFFE`，與獨立模型比對 40,000 組：回傳的索引皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-10d9a-find-free-slot-readable/test.py
```
