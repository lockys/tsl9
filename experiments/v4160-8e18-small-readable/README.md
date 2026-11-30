# v4.1.60 `0x8E18..0x8E88`：兩個小函式

- `0x8E18` `conn_release_all`：對 `GP+150`、`GP+154` 兩個 u16 連線 handle，各自在不等於 `0xFFFE`（空）時呼叫 `*(0x4017C)(handle)`。
- `0x8E6A` `adv_set_params`：把兩個 byte 存到 `GP+145`（廣播資料第 9 byte）與 `GP+146`（`0x8C82` 的慢速間隔旗標），再尾呼叫 `*(0x40058)(byte@GP+144, 1, 2)`。

`test.py`（`rv.py` 直譯器）在 provider 邊界停下，3,000 組隨機 handle／參數核對呼叫序列、引數、記憶體寫入與 SP（`verification.json`）。通過 clang riscv32 C11／C++17 編譯；欄位語意為推測，未與原始位元碼比對。`0x8E88` 起為較大的初始化函式，留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-8e18-small-readable/test.py
```
