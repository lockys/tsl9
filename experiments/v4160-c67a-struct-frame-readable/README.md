# v4.1.60 `0xC67A..0xC7E8`：7-byte 紀錄寫入 12-byte frame

`struct_frame.c`（僅離線結構化描述）：`GP+220` 起 7 bytes 紀錄（`w0`＝u32 @`GP+220`、`w1`＝u32 @`GP+224`）。

- `0xC67A`：清零 `0x2000BF18` 起 12 bytes 與 `GP+208` 起 8 bytes。`0xC798`：清零紀錄 7 bytes。
- `0xC6A8` `record_apply(frame)`：`w0` bit9 為 1 才處理；`(w0>>10)&63 != 0` 時以 `((w1&255)<<16)|(w0>>16)` 寫入 `frame[4..6]`；`val=(w1>>8)&31`：非 0 時 `frame[7]` 低 7 bits 設為 `val<=10 ? min((frame[7]&127)+val*10, 100) : val<=20 ? (val-10)*10 : 0`；`frame[2]!=0` 時 `frame[8]` 低 2 bits 設為 `(w1>>13)&3` 並 `0x12A08(frame)`。`val==0` 且未寫 `frame[4..6]` 時直接返回。
- `0xC776`：複製 7 bytes 到紀錄並對 frame 緩衝（`0x2000C290`）呼叫 `record_apply`。
- `0xC7AA`：存旗標 `0x2000BF26`；旗標為 0 時 `0xFAF8()`，`cfg[1]&4` 時 `0x82A8(1, 8, buf)` 讀第 8 筆記錄並在 `buf[2]!=0` 時送出。

`test.py`（`rv.py`；5 個邊界 stub）80,000 組隨機紀錄／frame／設定，涵蓋 5 種進入點：事件序列與引數、frame 最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xC7E8` 起（含 `rem` 與循環索引的函式）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-c67a-struct-frame-readable/test.py
```
