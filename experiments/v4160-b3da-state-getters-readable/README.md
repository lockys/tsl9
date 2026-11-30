# v4.1.60 `0xB3DA`／`0xB3E4`／`0xB3EE`／`0xB3F8`：變更偵測狀態取值器

`state_getters.c`（僅離線結構化描述）。讀取變更偵測處理器（`0xB372`／`0xB390`）所維護之「最後已知訊框欄位」狀態的四個取值器，各自從 RAM 回傳一個已存值：

- `0xB3DA` → `*(u16)0x2000BEF6`
- `0xB3E4` → `*(u8)0x2000BEF4`（`frame[8]` 監看位元組）
- `0xB3EE` → `*(u16)0x2000BEFA`（B 監看半字）
- `0xB3F8` → `*(u16)0x2000BEF8`（A 監看半字）

`test.py`：以 `rv.py` 從各入口執行原始指令，隨機化對應 RAM 位置的值，與獨立模型比對共 80,000 組：每個取值器回傳的值皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-b3da-state-getters-readable/test.py
```
