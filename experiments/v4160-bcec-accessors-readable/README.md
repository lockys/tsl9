# v4.1.60 `0xBCEC..0xBD88`：小型存取函式

`accessors.c`（僅離線結構化描述）：RAM `0x2000BEFC/BEFD`（`w0`、`w1`）與 `0x2000BF0C..BF13`（`x0`、`x1`、`BF10/BF11` 陣列、`BF12`、`BF13`）上的 10 個小函式：`0xBCEC`／`0xBCF6` 讀取 `w0`／`w1`；`0xBD00` 寫 `w1`；`0xBD0A`：`w1 != v` 且 `0xD052() != 2` 時 `0x171DE()` 並令 `x0=15`；`0xBD3A`：`x1=12`；`0xBD46`／`0xBD50`：回傳 `BF11`／`BF10` 位址；`0xBD5A`／`0xBD64`：寫／讀 `BF13`；`0xBD6E`：寫 `BF12`、呼叫 `0xF058()`、`0x13D48(0)`。

`test.py`（`rv.py`；3 個邊界 stub）30,000 組隨機 RAM／參數／probe 回傳，涵蓋 10 個函式：事件序列、回傳值與 RAM 最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xBD88` 起（較大的 frame 處理）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-bcec-accessors-readable/test.py
```
