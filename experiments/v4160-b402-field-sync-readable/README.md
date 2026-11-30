# v4.1.60 `0xB402..0xB5C4`：frame 欄位同步與小函式

`field_sync.c`（僅離線結構化描述；U 區塊 `0x2000BEEC`：`+0` a_cur、`+1` a_want、`+2` b_cur、`+3` b_want、`+4` deadline u32；`GP+357` kind、`cfg[96]`）：

- `0xB402` `field_sync`（kind 須為 3）：`msg[6]>>5` 與 `b_cur` 不同時，兩者皆更新並 `0x13D48(0)`；`b_cur != b_want` 時把 `msg[6]` 高 3 bits 改為 `b_want`；對 `msg[5]` 的 `[5:4]` 同理處理 a 組。deadline 非 0 時：`now < deadline` 且 `0xF65C`、`0xD3E8` 皆為 0 且 `((msg[6]&28)−4)&248 != 0` → `msg[5]=101`、`msg[6]` 的 `[4:2]` 設為 1 並送出；否則呼叫逾時回呼 `0xB254(0)`。有欄位被改（且未走前一路徑）時送出 `0x12A08`。
- `0xB520`：`cfg[96]&192`、`(kind−1)&255 ≤ 3` 且兩個 gate 為 0 時 `timer_start(0xB29A, 0, 3000, 0)`。
- `0xB572`／`0xB594`：`a_want = (v==0)+1`／`b_want = v ? 4 : 1`，皆呼叫 `0x9792(v)`，後者再 `0x13D48(0)`；`0xB584`（`a_want==1`）、`0xB5B4`（`b_want>=2`）：getter。

`test.py`（`rv.py`；8 個邊界 stub）60,000 組隨機設定／U 區塊／frame／callee 回傳／now，涵蓋 6 種進入點；其中 5,438 次送出 frame：事件序列與引數（含送出的 12 bytes）、U 區塊最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實，僅描述運算。`0xB5C4` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-b402-field-sync-readable/test.py
```
